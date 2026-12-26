#include "RevoltGrip.h"

#include "Engine/SkeletalMesh.h"

namespace RevoltGrip
{
#include "RevoltGripMoves.inl"

	static const TArray<FMoment>* KeysOf(ERevoltMove Move)
	{
		switch (Move)
		{
		case ERevoltMove::SlashLeft: return &Move_one;
		case ERevoltMove::SlashRight: return &Move_two;
		case ERevoltMove::Wheel: return &Move_wheel;
		case ERevoltMove::Rush: return &Move_rush;
		case ERevoltMove::Split: return &Move_split;
		case ERevoltMove::FlingRight: return &Move_fling_r;
		case ERevoltMove::FlingLeft: return &Move_fling_l;
		default: return nullptr;
		}
	}

	/** Turns that carry one pair of directions onto another */
	static FQuat Onto(const FVector& A, const FVector& ASide, const FVector& B, const FVector& BSide)
	{
		return (FRotationMatrix::MakeFromXY(B, BSide).ToQuat() * FRotationMatrix::MakeFromXY(A, ASide).ToQuat().Inverse()).GetNormalized();
	}

	static FRevoltGrip Mix(const FRevoltGrip& A, const FRevoltGrip& B, float T)
	{
		FRevoltGrip Out;
		Out.Hand = FMath::Lerp(A.Hand, B.Hand, T);
		const FQuat Turn = FQuat::Slerp(FQuat::Identity, Onto(A.Handle, A.Blade, B.Handle, B.Blade), T);
		Out.Handle = Turn.RotateVector(A.Handle.GetSafeNormal());
		Out.Blade = Turn.RotateVector((A.Blade - A.Handle.GetSafeNormal() * FVector::DotProduct(A.Blade, A.Handle.GetSafeNormal())).GetSafeNormal());
		Out.Yaw = FMath::Lerp(A.Yaw, B.Yaw, T); Out.Lean = FMath::Lerp(A.Lean, B.Lean, T); Out.Own = FMath::Lerp(A.Own, B.Own, T);
		Out.Right = FMath::Lerp(A.Right, B.Right, T); Out.Left = FMath::Lerp(A.Left, B.Left, T); Out.LeftHolds = FMath::Lerp(A.LeftHolds, B.LeftHolds, T);
		return Out;
	}

	static FRevoltGrip At(const TArray<FMoment>& Keys, float T, const FRevoltGrip& From)
	{
		for (int32 i = 1; i < Keys.Num(); ++i)
		{
			if (T > Keys[i].At) { continue; }
			const float X = FMath::Clamp((T - Keys[i - 1].At) / (Keys[i].At - Keys[i - 1].At), 0.0f, 1.0f);
			// Gathers itself, cuts at full speed, and settles
			return Mix(i == 1 ? From : Keys[i - 1].Pose, Keys[i].Pose, i == 1 || i == Keys.Num() - 1 ? FMath::SmoothStep(0.0f, 1.0f, X) : X);
		}
		return Keys.Last().Pose;
	}

	// The handle is a little bent: Tools/make_scythe.py. Unreal mirrored the model on the way in, so its blade points to -Y.
	static float Bend(float Z) { return -7.0f * FMath::Sin((Z + 85.0f) / 165.0f * UE_PI * 1.5f); }
	static FVector Lie(float Z) { return FVector(0, -7.0f * UE_PI * 1.5f / 165.0f * FMath::Cos((Z + 85.0f) / 165.0f * UE_PI * 1.5f), 1).GetSafeNormal(); }
}

void URevoltBody::Swing(ERevoltMove NewMove)
{
	From = Move == ERevoltMove::None ? RevoltGrip::Carry : Now;
	Move = NewMove;
	MoveTime = 0.0f;
	HoldAt = -1.0f;
	if (Move == ERevoltMove::Carry && From.Own == 0.0f && From.Right == RevoltGrip::Carry.Right) { MoveTime = 1.0f; }
}

void URevoltBody::TickSwing(float DeltaSeconds)
{
	using namespace RevoltGrip;
	if (Move == ERevoltMove::None) { return; }
	MoveTime += DeltaSeconds;
	if (HoldAt >= 0.0f) { MoveTime = FMath::Min(MoveTime, HoldAt); }
	const TArray<FMoment>* Keys = KeysOf(Move);
	Now = Keys ? At(*Keys, MoveTime, From) : Mix(From, Move == ERevoltMove::Reaper ? Reaper : Carry, FMath::SmoothStep(0.0f, 1.0f, FMath::Min(MoveTime / 0.22f, 1.0f)));
	if (Keys && MoveTime >= Keys->Last().At) { Move = ERevoltMove::Carry; From = Now; MoveTime = 1.0f; }
}

void URevoltBody::ShowMove(ERevoltMove WhichMove, float Time)
{
	using namespace RevoltGrip;
	Move = WhichMove;
	const TArray<FMoment>* Keys = KeysOf(Move);
	Now = Keys ? At(*Keys, Time, Carry) : Move == ERevoltMove::Reaper ? Reaper : Carry;
}

void URevoltBody::HoldTool(TArray<FTransform>& Bones, const FReferenceSkeleton& Tree)
{
	using namespace RevoltGrip;
	const USkeletalMesh* Mesh = GetSkeletalMeshAsset();
	if (RestOf.Get() != Mesh)
	{
		RestOf = Mesh;
		Rest = Tree.GetRefBonePose();
		for (int32 i = 1; i < Rest.Num(); ++i) { Rest[i] = Rest[i] * Rest[Tree.GetParentIndex(i)]; }
	}
	auto Find = [&Tree](const TCHAR* Name) { return Tree.FindBoneIndex(FName(Name)); };
	auto MoveWithChildren = [&Bones, &Tree](int32 Joint, const FQuat& Turn, const FVector& To)
	{
		const FVector Pivot = Bones[Joint].GetLocation();
		for (int32 i = Joint; i < Bones.Num(); ++i)
		{
			if (i != Joint && !Tree.BoneIsChildOf(i, Joint)) { continue; }
			Bones[i].SetLocation(To + Turn.RotateVector(Bones[i].GetLocation() - Pivot));
			Bones[i].SetRotation((Turn * Bones[i].GetRotation()).GetNormalized());
		}
	};
	const int32 Chest = Find(TEXT("spine_05")), Head = Find(TEXT("head")), ArmR = Find(TEXT("upperarm_r")), ArmL = Find(TEXT("upperarm_l"));
	if (Chest == INDEX_NONE || Head == INDEX_NONE || ArmR == INDEX_NONE || ArmL == INDEX_NONE) { return; }

	// The chest drives the swing. The head keeps looking ahead.
	if (Now.Own > 0.001f)
	{
		const FQuat Want = FQuat(FVector::ZAxisVector, -FMath::DegreesToRadians(Now.Yaw)) * FQuat(FVector::XAxisVector, -FMath::DegreesToRadians(Now.Lean));
		const FQuat Is = Bones[Chest].GetRotation() * Rest[Chest].GetRotation().Inverse();
		const FQuat Part = FQuat::Slerp(FQuat::Identity, Want * Is.Inverse(), Now.Own / 5.0f);
		for (const TCHAR* Name : { TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04"), TEXT("spine_05") })
		{
			const int32 Joint = Find(Name);
			if (Joint != INDEX_NONE) { MoveWithChildren(Joint, Part, Bones[Joint].GetLocation()); }
		}
		const FQuat Ahead = Rest[Head].GetRotation() * Bones[Head].GetRotation().Inverse();
		MoveWithChildren(Head, FQuat::Slerp(FQuat::Identity, Ahead, Now.Own * 0.75f), Bones[Head].GetLocation());
	}

	// X is the body's left and Y its front, so forward, right and up are:
	const FVector Middle = (Bones[ArmL].GetLocation() + Bones[ArmR].GetLocation()) * 0.5f, Up = FVector::ZAxisVector;
	const FVector Right = (Bones[ArmR].GetLocation() - Bones[ArmL].GetLocation()).GetSafeNormal2D();
	const FVector Forward(Right.Y, -Right.X, 0.0f);
	auto InBody = [&](const FVector& V) { return Forward * V.X + Right * V.Y + Up * V.Z; };
	const FQuat Lying = FRotationMatrix::MakeFromZY(InBody(Now.Handle), -InBody(Now.Blade)).ToQuat();
	auto Point = [&Lying](float Z) { return Lying.RotateVector(FVector(0, Bend(Z), Z)); };
	FVector Origin = Middle + InBody(Now.Hand) - Point(Now.Right);

	for (int32 Side = 0; Side < 2; ++Side)
	{
		const bool bRight = Side == 0;
		const float Holds = bRight ? 1.0f : Now.LeftHolds;
		if (Holds < 0.01f) { continue; }
		const int32 Upper = bRight ? ArmR : ArmL, Lower = Find(bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l")), Hand = Find(bRight ? TEXT("hand_r") : TEXT("hand_l"));
		const FVector A0 = Rest[Upper].GetLocation(), B0 = Rest[Lower].GetLocation(), C0 = Rest[Hand].GetLocation(), E0 = (C0 - B0).GetSafeNormal();
		const float L1 = (B0 - A0).Size(), L2 = (C0 - B0).Size();
		const FVector Shoulder = Bones[Upper].GetLocation(), Hint = InBody(FVector(-0.35f, bRight ? 0.75f : -0.75f, -0.75f));

		FVector Elbow, Wrist;
		FQuat Fist;
		float Best = UE_MAX_FLT;
		// If the left hand can't reach its place, it slides along the handle to where it can
		for (int32 Try = 0; Try < (bRight ? 1 : 27) && Best > 0.5f; ++Try)
		{
			const float Z = (bRight ? Now.Right : Now.Left) + 3.0f * ((Try + 1) / 2) * (Try % 2 ? 1.0f : -1.0f);
			if (Try > 0 && (Z < -78.0f || Z > Now.Right - 13.0f)) { continue; }
			const FVector Grip = Origin + Point(Z), Axis = Lying.RotateVector(Lie(Z));
			FVector Fore = (Grip - Shoulder).GetSafeNormal(), NewElbow, NewWrist;
			FQuat NewFist;
			float Off = 0.0f;
			for (int32 Pass = 0; Pass < 5; ++Pass)
			{
				NewFist = Onto(Along[Side], E0, Axis, Fore);
				const FVector To = Grip - NewFist.RotateVector(Through[Side] - C0) - Shoulder;
				const float Far = To.Size(), Reach = FMath::Clamp(Far, 12.0f, (L1 + L2) * 0.985f);
				const FVector Way = To / Far, Out = (Hint - Way * FVector::DotProduct(Hint, Way)).GetSafeNormal();
				const float Cos = FMath::Clamp((L1 * L1 + Reach * Reach - L2 * L2) / (2.0f * L1 * Reach), -1.0f, 1.0f);
				NewElbow = Shoulder + (Way * Cos + Out * FMath::Sqrt(1.0f - Cos * Cos)) * L1;
				NewWrist = Shoulder + Way * Reach;
				Fore = (NewWrist - NewElbow).GetSafeNormal();
				Off = FMath::Abs(Far - Reach);
			}
			if (Off < Best - 0.5f || Try == 0) { Best = Off; Elbow = NewElbow; Wrist = NewWrist; Fist = NewFist; }
		}

		const FVector Hinge0 = FVector::CrossProduct(B0 - A0, C0 - B0), Hinge = FVector::CrossProduct(Elbow - Shoulder, Wrist - Elbow);
		const FQuat UpperTurn = Onto(B0 - A0, Hinge0, Elbow - Shoulder, Hinge);
		FQuat LowerTurn = Onto(C0 - B0, Hinge0, Wrist - Elbow, Hinge);
		// Half of the wrist's twist belongs to the forearm
		const FVector Bone = (Wrist - Elbow).GetSafeNormal();
		LowerTurn = FQuat(Bone, (Fist * LowerTurn.Inverse()).GetTwistAngle(Bone) * 0.5f) * LowerTurn;

		auto Put = [&](int32 Joint, const FQuat& Turn, const FVector& To)
		{
			const FQuat Full = (Turn * Rest[Joint].GetRotation()) * Bones[Joint].GetRotation().Inverse();
			MoveWithChildren(Joint, FQuat::Slerp(FQuat::Identity, Full, Holds), FMath::Lerp(Bones[Joint].GetLocation(), To, Holds));
		};
		Put(Upper, UpperTurn, Shoulder);
		Put(Lower, LowerTurn, Elbow);
		Put(Hand, Fist, Wrist);
		if (bRight)
		{
			Origin = Wrist + Fist.RotateVector(Through[0] - C0) - Point(Now.Right);
			InHand = FTransform(Lying, Origin).GetRelativeTransform(FTransform(Bones[Hand].GetRotation(), Bones[Hand].GetLocation()));
		}
	}
}

void URevoltBody::FinalizeBoneTransform()
{
	TArray<FTransform>& Bones = GetEditableComponentSpaceTransforms();
	const USkeletalMesh* Mesh = GetSkeletalMeshAsset();
	const bool bReady = Mesh && Bones.Num() == Mesh->GetRefSkeleton().GetNum();
	if (bReady)
	{
		const FReferenceSkeleton& Tree = Mesh->GetRefSkeleton();
		if (bHoldRoot)
		{
			const FVector Gone(Bones[0].GetLocation().X, Bones[0].GetLocation().Y, 0.0f);
			for (FTransform& Bone : Bones) { Bone.AddToTranslation(-Gone); }
		}
		for (const TPair<FName, FQuat>& One : Turns)
		{
			const int32 Joint = Tree.FindBoneIndex(One.Key);
			if (Joint == INDEX_NONE || One.Value.IsIdentity()) { continue; }
			const FVector Pivot = Bones[Joint].GetLocation();
			// Parents always come before their children in the list
			for (int32 i = Joint; i < Bones.Num(); ++i)
			{
				if (i != Joint && !Tree.BoneIsChildOf(i, Joint)) { continue; }
				Bones[i].SetLocation(Pivot + One.Value.RotateVector(Bones[i].GetLocation() - Pivot));
				Bones[i].SetRotation((One.Value * Bones[i].GetRotation()).GetNormalized());
			}
		}
		if (Move != ERevoltMove::None && !IsSimulatingPhysics()) { HoldTool(Bones, Tree); }
	}
	Super::FinalizeBoneTransform();
	if (bReady && Tool && Move != ERevoltMove::None && !IsSimulatingPhysics()) { Tool->SetRelativeTransform(InHand); }
}
