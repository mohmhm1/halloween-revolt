#include "RevoltBoss.h"

#include "RevoltBlood.h"
#include "RevoltGameMode.h"
#include "RevoltSnow.h"
#include "RevoltHeroCharacter.h"
#include "AIController.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequence.h"
#include "Blueprint/UserWidget.h"
#include "Components/CapsuleComponent.h"
#include "Components/DecalComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HalloweenRevolt.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

ARevoltBoss::ARevoltBoss()
{
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> Body(TEXT("/Game/Art/Elves/SK_Santa.SK_Santa"));
	static ConstructorHelpers::FClassFinder<UAnimInstance> Moves(TEXT("/Game/Variant_Combat/Anims/ABP_Manny_Combat"));
	static ConstructorHelpers::FClassFinder<UUserWidget> Bar(TEXT("/Game/Variant_Combat/UI/UI_LifeBar"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> Swing(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_03.MM_Attack_03"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> Slam(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_ChargedAttack.MM_ChargedAttack"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Paint(TEXT("/Game/Revolt/VFX/M_Warning.M_Warning"));
	SwingClip = Swing.Object;
	SlamClip = Slam.Object;
	MarkMaterial = Paint.Object;

	GetMesh()->SetSkeletalMeshAsset(Body.Object);
	GetMesh()->SetAnimInstanceClass(Moves.Class);
	GetMesh()->SetRelativeLocationAndRotation(FVector(0, 0, -90), FRotator(0, -90, 0));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	GetMesh()->SetCollisionObjectType(ECC_PhysicsBody);
	GetMesh()->SetCollisionResponseToAllChannels(ECR_Ignore);
	GetMesh()->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	// The template needs this small bar to exist. His real one is drawn across the top of the screen.
	if (UWidgetComponent* Floating = Cast<UWidgetComponent>(GetDefaultSubobjectByName(TEXT("LifeBar"))))
	{
		Floating->SetWidgetClass(Bar.Class);
		Floating->SetHiddenInGame(true);
	}

	Rage = CreateDefaultSubobject<UPointLightComponent>(TEXT("Rage"));
	Rage->SetupAttachment(RootComponent);
	// Low and well in front, so it warms the coat and the snow without bleaching his face
	Rage->SetRelativeLocation(FVector(110, 0, -35));
	Rage->SetIntensityUnits(ELightUnits::Candelas);
	Rage->SetIntensity(0.0f);
	Rage->SetLightColor(FLinearColor(1.0f, 0.07f, 0.03f));
	Rage->SetAttenuationRadius(700.0f);
	Rage->SetCastShadows(false);
	// On him alone: it used to paint the hero the same red as his coat
	Rage->SetLightingChannels(false, false, true);
	GetMesh()->SetLightingChannels(true, false, true);

	AIControllerClass = AAIController::StaticClass();
	PelvisBoneName = TEXT("pelvis");
	MaxHP = 50.0f;
	EnemyScale = 1.9f;
	SizeVariation = 0.0f;
	DeathRemovalTime = 120.0f;
	GetCharacterMovement()->bUseControllerDesiredRotation = false;
	GetCharacterMovement()->bOrientRotationToMovement = false;
	GetCharacterMovement()->MaxAcceleration = 5000.0f;
	GetCharacterMovement()->Mass = 1000.0f;
}

void ARevoltBoss::BeginPlay()
{
	Super::BeginPlay();

	TArray<AActor*> Trees;
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("VillageTree"), Trees);
	bHasTree = !Trees.IsEmpty();
	if (bHasTree) { TreeAt = Trees[0]->GetActorLocation(); }

	Voice = 1.0f;
	// The clips lunge forward, which would carry him out of the mark he has just painted
	if (UAnimInstance* Anim = GetMesh()->GetAnimInstance()) { Anim->SetRootMotionMode(ERootMotionMode::IgnoreRootMotion); }
	Enter(EBossMove::Arrive, 3.2f);
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed * 0.8f;
	ARevoltGameMode::SoundFlat(this, TEXT("bosslaugh"), 1.0f);
}

void ARevoltBoss::EndPlay(EEndPlayReason::Type Reason)
{
	ClearMark();
	Super::EndPlay(Reason);
}

FString ARevoltBoss::Describe() const
{
	static const TCHAR* const Names[] = { TEXT("Arrive"), TEXT("Stalk"), TEXT("SwingUp"), TEXT("SlamUp"), TEXT("ChargeUp"), TEXT("Charge"), TEXT("Rest"), TEXT("Roar"), TEXT("Dead") };
	return FString::Printf(TEXT("%s at=%s hp=%.0f angry=%d speed=%.0f"), Names[(int32)Move], *GetActorLocation().ToCompactString(), CurrentHP, bAngry, GetVelocity().Size2D());
}

void ARevoltBoss::Enter(EBossMove NewMove, float Seconds)
{
	Move = NewMove;
	MoveStart = GetWorld()->GetTimeSeconds();
	MoveEnd = MoveStart + Seconds;
	bIsAttacking = Move == EBossMove::SwingUp || Move == EBossMove::SlamUp || Move == EBossMove::ChargeUp || Move == EBossMove::Charge;
	if (Move != EBossMove::Stalk && Move != EBossMove::Arrive)
	{
		if (AAIController* Legs = Cast<AAIController>(GetController())) { Legs->StopMovement(); }
	}
	if (Move == EBossMove::Stalk)
	{
		GetCharacterMovement()->MaxWalkSpeed = WalkSpeed * (bAngry ? 1.25f : 1.0f);
		BestDistance = TNumericLimits<float>::Max();
		LastProgress = MoveStart;
	}
	UE_LOG(LogHalloweenRevolt, Verbose, TEXT("REVOLT boss %s"), *Describe());
}

void ARevoltBoss::Act(UAnimSequence* Clip, float Speed, float From)
{
	if (UAnimInstance* Anim = GetMesh()->GetAnimInstance())
	{
		Anim->PlaySlotAnimationAsDynamicMontage(Clip, TEXT("DefaultSlot"), 0.15f, 0.3f, Speed, 1, -1.0f, From);
	}
}

void ARevoltBoss::TurnTo(const FVector& Direction, float DegreesPerSecond, float DeltaSeconds)
{
	const float Wanted = Direction.Rotation().Yaw;
	SetActorRotation(FRotator(0.0f, FMath::FixedTurn(GetActorRotation().Yaw, Wanted, DegreesPerSecond * DeltaSeconds), 0.0f));
}

void ARevoltBoss::WalkTo(const AActor& Hero)
{
	const float Now = GetWorld()->GetTimeSeconds();
	AAIController* Legs = Cast<AAIController>(GetController());
	if (!Legs || Now < NextPath) { return; }
	NextPath = Now + 0.3f;
	FVector Goal = Hero.GetActorLocation();

	// The walkable paths are drawn for elves. He is wider, so he rounds the tree in a circle of his own.
	const FVector Me = GetActorLocation();
	const FVector2D Trunk(TreeAt), Out = FVector2D(Me) - Trunk, HeroOut = FVector2D(Goal) - Trunk;
	const FVector Nearest = FMath::ClosestPointOnSegment(FVector(Trunk, 0), FVector(Me.X, Me.Y, 0), FVector(Goal.X, Goal.Y, 0));
	if (bHasTree && FVector2D::DotProduct(Out, HeroOut) < Out.Size() * HeroOut.Size() * 0.77f && FVector2D::Distance(FVector2D(Nearest), Trunk) < TreeRound - 40.0f)
	{
		const float From = FMath::RadiansToDegrees(FMath::Atan2(Out.Y, Out.X)), To = FMath::RadiansToDegrees(FMath::Atan2(HeroOut.Y, HeroOut.X));
		const float Step = FMath::Max(40.0f, FMath::RadiansToDegrees(FMath::Acos(FMath::Min(TreeRound / FMath::Max(Out.Size(), 1.0f), 1.0f))));
		const float Turn = FMath::DegreesToRadians(From + FMath::Clamp(FMath::FindDeltaAngleDegrees(From, To), -Step, Step));
		Goal = FVector(Trunk + FVector2D(FMath::Cos(Turn), FMath::Sin(Turn)) * TreeRound, Me.Z);
	}
	Legs->MoveToLocation(Goal, 60.0f);
}

void ARevoltBoss::PaintMark(const FVector& Centre, float Along, float Across, bool bLane)
{
	ClearMark();
	FVector Ground = Centre;
	FHitResult Floor;
	if (GetWorld()->LineTraceSingleByObjectType(Floor, Centre + FVector(0, 0, 100), Centre - FVector(0, 0, 900), FCollisionObjectQueryParams(ECC_WorldStatic))) { Ground = Floor.ImpactPoint; }
	Mark = UGameplayStatics::SpawnDecalAtLocation(this, MarkMaterial, FVector(140.0f, Across, Along), Ground, FRotator(-90.0f, GetActorRotation().Yaw, 0.0f));
	if (!Mark) { return; }
	Mark->SetFadeScreenSize(0.0f);
	MarkPaint = Mark->CreateDynamicMaterialInstance();
	if (MarkPaint)
	{
		MarkPaint->SetScalarParameterValue(TEXT("Strip"), bLane ? 1.0f : 0.0f);
		MarkPaint->SetScalarParameterValue(TEXT("Fill"), 0.0f);
	}
}

void ARevoltBoss::ClearMark()
{
	if (Mark) { Mark->DestroyComponent(); }
	Mark = nullptr;
	MarkPaint = nullptr;
}

bool ARevoltBoss::Strike(const FVector& Centre, float Radius, float Damage, float Push)
{
	ARevoltHeroCharacter* Hero = Cast<ARevoltHeroCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Hero || !Hero->IsAlive() || FVector::Dist2D(Hero->GetActorLocation(), Centre) > Radius || FMath::Abs(Hero->GetActorLocation().Z - GetActorLocation().Z) > 300.0f) { return false; }
	const FVector Out = (Hero->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
	Hero->ApplyDamage(Damage, this, Hero->GetActorLocation() - Out * 30.0f, Out * Push + FVector(0, 0, 330));
	return true;
}

bool ARevoltBoss::IsInDanger(const FVector& At, FVector& Away) const
{
	const FVector From = GetActorLocation();
	switch (Move)
	{
	case EBossMove::SwingUp:
		Away = (At - From).GetSafeNormal2D();
		return FVector::Dist2D(At, SwingCentre()) < SwingRadius + 40.0f;
	case EBossMove::SlamUp:
		Away = (At - From).GetSafeNormal2D();
		return FVector::Dist2D(At, From) < SlamRadius + 40.0f;
	case EBossMove::ChargeUp:
	case EBossMove::Charge:
	{
		const FVector Along = Move == EBossMove::Charge ? ChargeAlong : GetActorForwardVector(), Side = FVector::CrossProduct(FVector::UpVector, Along);
		const float Off = FVector::DotProduct(At - From, Side), Ahead = FVector::DotProduct(At - From, Along);
		Away = Side * (Off < 0.0f ? -1.0f : 1.0f);
		return Ahead > -50.0f && Ahead < LaneLength + 100.0f && FMath::Abs(Off) < ChargeHalfWidth + 50.0f;
	}
	default:
		return false;
	}
}

void ARevoltBoss::ChooseAttack(float Distance)
{
	const float Now = GetWorld()->GetTimeSeconds();
	const APawn* Hero = UGameplayStatics::GetPlayerPawn(this, 0);
	const FVector Here = GetActorLocation(), There = Hero->GetActorLocation();
	const bool bStuck = Now - LastProgress > 2.5f;

	EBossMove Pick = EBossMove::Stalk;
	if (Distance < 330.0f)
	{
		Pick = FMath::FRand() < 0.6f ? EBossMove::SwingUp : EBossMove::SlamUp;
		if (Pick == LastAttack && SameAttacks >= 2) { Pick = Pick == EBossMove::SwingUp ? EBossMove::SlamUp : EBossMove::SwingUp; }
	}
	else if ((Distance > 550.0f || bStuck) && Now > NextCharge)
	{
		// Only down an open lane
		FHitResult Wall;
		const bool bBlocked = GetWorld()->SweepSingleByObjectType(Wall, Here, FVector(There.X, There.Y, Here.Z), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(60.0f));
		if (!bBlocked && Distance < ChargeLength) { Pick = EBossMove::ChargeUp; }
	}
	if (Pick == EBossMove::Stalk) { return; }

	SameAttacks = Pick == LastAttack ? SameAttacks + 1 : 1;
	LastAttack = Pick;
	ARevoltGameMode::Sound(this, TEXT("bossattack"), Here, 1.0f);
	const float H = Hurry();
	if (Pick == EBossMove::SwingUp)
	{
		Enter(Pick, SwingWindUp * H);
		// The fist lands 0.4 seconds into this move at normal speed
		Act(SwingClip, 0.4f / (SwingWindUp * H));
		PaintMark(SwingCentre(), SwingRadius, SwingRadius, false);
	}
	else if (Pick == EBossMove::SlamUp)
	{
		Enter(Pick, SlamWindUp * H);
		Act(SlamClip, 1.16f / (SlamWindUp * H));
		PaintMark(Here, SlamRadius, SlamRadius, false);
	}
	else
	{
		Enter(Pick, ChargeWindUp * H);
		Act(SlamClip, 0.6f / (ChargeWindUp * H));
		LaneLength = ChargeLength;
		PaintMark(Here + GetActorForwardVector() * LaneLength * 0.5f, LaneLength * 0.5f, ChargeHalfWidth, true);
	}
}

void ARevoltBoss::Tick(float DeltaSeconds)
{
	// Skips the elf's own thinking and giggling
	ACombatEnemy::Tick(DeltaSeconds);
	if (Move == EBossMove::Dead) { return; }
	TickBossSteps();
	ARevoltSnow::Walk(this, SnowFeet, 36.0f, 1.0f, DeltaSeconds);

	const float Now = GetWorld()->GetTimeSeconds();
	const float Done = FMath::Clamp((Now - MoveStart) / FMath::Max(MoveEnd - MoveStart, 0.01f), 0.0f, 1.0f);
	ARevoltHeroCharacter* Hero = Cast<ARevoltHeroCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (MarkPaint) { MarkPaint->SetScalarParameterValue(TEXT("Fill"), Done); }
	Rage->SetIntensity(FMath::FInterpTo(Rage->Intensity, bIsAttacking ? 8.0f : (bAngry ? 3.0f : 0.8f), DeltaSeconds, 6.0f));

	if (!Hero || !Hero->IsAlive())
	{
		// He has won: stop where he is and laugh
		if (Move != EBossMove::Rest)
		{
			ClearMark();
			Enter(EBossMove::Rest, 1000.0f);
			ARevoltGameMode::SoundFlat(this, TEXT("bosslaugh"), 0.9f);
		}
		return;
	}
	const FVector ToHero = (Hero->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
	const float Distance = FVector::Dist2D(Hero->GetActorLocation(), GetActorLocation());

	switch (Move)
	{
	case EBossMove::Arrive:
		TurnTo(ToHero, 160.0f, DeltaSeconds);
		if (Distance > 420.0f) { WalkTo(*Hero); }
		if (Now > MoveEnd)
		{
			Enter(EBossMove::Roar, 1.3f);
			ARevoltGameMode::Sound(this, TEXT("bossroar"), GetActorLocation(), 1.0f);
			Hero->Shake(1.0f);
		}
		break;

	case EBossMove::Roar:
		TurnTo(ToHero, 160.0f, DeltaSeconds);
		if (Now > MoveEnd) { Enter(EBossMove::Stalk, 0.0f); NextAttack = Now + 0.4f; }
		break;

	case EBossMove::Stalk:
		TurnTo(GetVelocity().Size2D() > 80.0f && Distance > 600.0f ? GetVelocity().GetSafeNormal2D() : ToHero, 200.0f, DeltaSeconds);
		if (Distance > 190.0f) { WalkTo(*Hero); }
		if (Distance < BestDistance - 40.0f || GetVelocity().Size2D() > 120.0f) { BestDistance = FMath::Min(BestDistance, Distance); LastProgress = Now; }
		if (Now > NextAttack && FVector::DotProduct(GetActorForwardVector(), ToHero) > 0.8f) { ChooseAttack(Distance); }
		break;

	case EBossMove::SwingUp:
		if (Now > MoveEnd)
		{
			ClearMark();
			ARevoltGameMode::Sound(this, TEXT("heavy"), GetActorLocation(), 1.0f, 0.7f);
			if (Strike(SwingCentre(), SwingRadius, SwingDamage, 550.0f)) { Hero->Shake(1.0f); }
			Enter(EBossMove::Rest, 1.2f * Hurry());
		}
		break;

	case EBossMove::SlamUp:
		if (Now > MoveEnd)
		{
			ClearMark();
			ARevoltGameMode::Sound(this, TEXT("slam"), GetActorLocation(), 1.0f);
			Strike(GetActorLocation(), SlamRadius, SlamDamage, 650.0f);
			Hero->Shake(FMath::GetMappedRangeValueClamped(FVector2f(400, 2000), FVector2f(2.2f, 0.6f), Distance));
			Enter(EBossMove::Rest, 1.8f * Hurry());
		}
		break;

	case EBossMove::ChargeUp:
		// He keeps aiming for the first part, then the lane stays put so it can be walked out of
		if (Done < 0.35f)
		{
			TurnTo(ToHero, 120.0f, DeltaSeconds);
			if (Mark) { Mark->SetWorldLocationAndRotation(FVector(FVector2D(GetActorLocation() + GetActorForwardVector() * LaneLength * 0.5f), Mark->GetComponentLocation().Z), FRotator(-90.0f, GetActorRotation().Yaw, 0.0f)); }
		}
		if (Now > MoveEnd)
		{
			ChargeFrom = GetActorLocation();
			ChargeAlong = GetActorForwardVector();
			bChargeHit = false;
			if (UAnimInstance* Anim = GetMesh()->GetAnimInstance()) { Anim->StopAllMontages(0.2f); }
			Enter(EBossMove::Charge, LaneLength / ChargeSpeed + 0.25f);
			GetCharacterMovement()->MaxWalkSpeed = ChargeSpeed;
			ARevoltGameMode::Sound(this, TEXT("bossroar"), GetActorLocation(), 0.8f, 1.15f);
		}
		break;

	case EBossMove::Charge:
	{
		AddMovementInput(ChargeAlong, 1.0f, true);
		if (!bChargeHit && Strike(GetActorLocation() + ChargeAlong * 60.0f, ChargeHalfWidth + 20.0f, ChargeDamage, 700.0f)) { bChargeHit = true; Hero->Shake(1.8f); }
		const bool bHitWall = Now - MoveStart > 0.35f && GetVelocity().Size2D() < 350.0f;
		if (bHitWall || Now > MoveEnd || FVector::Dist2D(GetActorLocation(), ChargeFrom) > LaneLength)
		{
			ClearMark();
			GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
			NextCharge = Now + 5.0f * Hurry();
			if (bHitWall && !bChargeHit)
			{
				ARevoltGameMode::Sound(this, TEXT("slam"), GetActorLocation(), 0.8f, 1.2f);
				Hero->Shake(1.0f);
			}
			// Running into a house leaves him dazed for longer
			Enter(EBossMove::Rest, bHitWall ? 2.4f : 1.4f);
		}
		break;
	}

	case EBossMove::Rest:
		if (Now > MoveEnd)
		{
			if (!bAngry && GetHealthFraction() <= 0.5f)
			{
				bAngry = true;
				Enter(EBossMove::Roar, 1.6f);
				ARevoltGameMode::SoundFlat(this, TEXT("bossroar"), 1.0f);
				Hero->Shake(1.6f);
				if (ARevoltGameMode* Mode = GetWorld()->GetAuthGameMode<ARevoltGameMode>()) { Mode->CallHelpers(Helpers); }
				break;
			}
			Enter(EBossMove::Stalk, 0.0f);
			NextAttack = Now + FMath::FRandRange(0.35f, 0.9f) * Hurry();
		}
		break;

	default:
		break;
	}
}

void ARevoltBoss::TickBossSteps()
{
	const float Gap = GetMesh()->GetSocketLocation(TEXT("foot_l")).Z - GetMesh()->GetSocketLocation(TEXT("foot_r")).Z;
	if (GetVelocity().SizeSquared2D() < FMath::Square(60.0f) || FMath::Abs(Gap) < 6.0f || bStepLeft == (Gap < 0.0f)) { return; }
	bStepLeft = Gap < 0.0f;
	ARevoltGameMode::Sound(this, TEXT("bossstep"), GetActorLocation() - FVector(0, 0, 150), 0.9f);
	if (ARevoltHeroCharacter* Hero = Cast<ARevoltHeroCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
	{
		Hero->Shake(FMath::GetMappedRangeValueClamped(FVector2f(300, 1500), FVector2f(0.28f, 0.0f), GetDistanceTo(Hero)));
	}
}

void ARevoltBoss::ApplyDamage(float Damage, AActor* DamageCauser, const FVector& DamageLocation, const FVector& DamageImpulse)
{
	// Too big to be knocked about or interrupted
	if (TakeDamage(Damage, FDamageEvent(), nullptr, DamageCauser) > 0.0f && CurrentHP > 0.0f)
	{
		ARevoltGameMode::Sound(this, TEXT("bosshurt"), GetActorLocation(), 0.8f);
	}
}

float ARevoltBoss::TakeDamage(float Damage, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	if (CurrentHP <= 0.0f) { return 0.0f; }
	CurrentHP -= Damage;
	ARevoltBlood::Stain(GetMesh(), 0.2f + 0.6f * (1.0f - CurrentHP / MaxHP));
	if (CurrentHP <= 0.0f) { HandleDeath(); }
	return Damage;
}

void ARevoltBoss::HandleDeath()
{
	ClearMark();
	Enter(EBossMove::Dead, 0.0f);
	Rage->SetIntensity(0.0f);
	ARevoltGameMode::SoundFlat(this, TEXT("bossdie"), 1.0f);
	if (UAnimInstance* Anim = GetMesh()->GetAnimInstance()) { Anim->StopAllMontages(0.1f); }
	ARevoltBlood::Pool(this, GetMesh(), TEXT("spine_03"), 2.4f);
	ACombatEnemy::HandleDeath();
}
