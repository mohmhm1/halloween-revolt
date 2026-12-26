#include "RevoltBlood.h"

#include "RevoltGameMode.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

ARevoltBlood::ARevoltBlood()
{
	PrimaryActorTick.bCanEverTick = true;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Drop(TEXT("/Game/Revolt/VFX/M_BloodDrop.M_BloodDrop"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Haze(TEXT("/Game/Revolt/VFX/M_BloodMist.M_BloodMist"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Splat(TEXT("/Game/Revolt/VFX/M_BloodStain.M_BloodStain"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Spatter(TEXT("/Game/Revolt/VFX/M_BloodSpatter.M_BloodSpatter"));
	StainMaterial = Splat.Object;
	SpatterMaterial = Spatter.Object;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	auto Many = [this](const TCHAR* Name, UStaticMesh* Mesh, UMaterialInterface* Material)
	{
		UInstancedStaticMeshComponent* Set = CreateDefaultSubobject<UInstancedStaticMeshComponent>(Name);
		Set->SetupAttachment(RootComponent);
		Set->SetStaticMesh(Mesh);
		Set->SetMaterial(0, Material);
		Set->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Set->SetCastShadow(false);
		Set->SetCanEverAffectNavigation(false);
		Set->SetReceivesDecals(false);
		return Set;
	};
	Drops = Many(TEXT("Drops"), Sphere.Object, Drop.Object);
	Mist = Many(TEXT("Mist"), Plane.Object, Haze.Object);
	Mist->SetNumCustomDataFloats(1);
}

void ARevoltBlood::BeginPlay()
{
	Super::BeginPlay();
	// Made up front, so the first hit doesn't stutter
	const FTransform Away(FQuat::Identity, FVector(0, 0, -50000), FVector(0.001f));
	TArray<FTransform> None;
	None.Init(Away, MostDrops);
	Drops->AddInstances(None, false, true);
	None.SetNum(MostPuffs);
	Mist->AddInstances(None, false, true);
}

ARevoltBlood* ARevoltBlood::Find(const UObject* From)
{
	UWorld* World = From ? From->GetWorld() : nullptr;
	if (!World || !World->IsGameWorld() || World->bIsTearingDown) { return nullptr; }
	TActorIterator<ARevoltBlood> It(World);
	return It ? *It : World->SpawnActor<ARevoltBlood>();
}

void ARevoltBlood::Splash(const UObject* From, const FVector& At, const FVector& Along, float Amount)
{
	if (ARevoltBlood* Blood = Find(From)) { Blood->Burst(At, Along.GetSafeNormal(), Amount); ARevoltGameMode::Sound(From, TEXT("splat"), At, 0.45f * FMath::Min(Amount, 1.8f)); }
}

void ARevoltBlood::Pool(const UObject* From, UMeshComponent* Body, FName Bone, float Size)
{
	if (ARevoltBlood* Blood = Find(From)) { Blood->Pooling.Add({ Body, Bone, Size, Blood->GetWorld()->GetTimeSeconds() + 1.1f }); }
}

void ARevoltBlood::Stain(UMeshComponent* Body, float Wet, float Size)
{
	const ARevoltBlood* Blood = Find(Body);
	if (!Blood || !Blood->SpatterMaterial) { return; }
	UMaterialInstanceDynamic* Coat = Cast<UMaterialInstanceDynamic>(Body->GetOverlayMaterial());
	if (!Coat)
	{
		if (Wet <= 0.0f) { return; }
		Coat = UMaterialInstanceDynamic::Create(Blood->SpatterMaterial, Body);
		Coat->SetScalarParameterValue(TEXT("Seed"), FMath::FRandRange(0.0f, 9.0f));
		Coat->SetScalarParameterValue(TEXT("Size"), Size);
		Body->SetOverlayMaterial(Coat);
	}
	Coat->SetScalarParameterValue(TEXT("Wet"), FMath::Clamp(Wet, 0.0f, 1.0f));
	if (Wet <= 0.0f) { Body->SetOverlayMaterial(nullptr); }
}

bool ARevoltBlood::GroundUnder(const FVector& At, FVector& Ground, FVector& Up) const
{
	FHitResult Floor;
	if (!GetWorld()->LineTraceSingleByObjectType(Floor, At + FVector(0, 0, 40), At - FVector(0, 0, 600), FCollisionObjectQueryParams(ECC_WorldStatic))) { return false; }
	Ground = Floor.ImpactPoint;
	Up = Floor.ImpactNormal;
	return true;
}

int32 ARevoltBlood::Paint(const FVector& Above, float Yaw, float Size, int32 Tile)
{
	FVector Ground, Up;
	if (!StainMaterial || !GroundUnder(Above, Ground, Up)) { return -1; }
	int32 Which = Marks.Num();
	// A decal looks along its X axis. Its picture's U runs along Z, so Z is the way the blood was thrown.
	const FQuat Facing = FRotationMatrix::MakeFromXZ(-Up, FRotator(0.0f, Yaw, 0.0f).Vector()).ToQuat();
	const FVector Box(45.0f, Size, Size);
	if (Which < MostMarks)
	{
		UDecalComponent* Mark = UGameplayStatics::SpawnDecalAtLocation(this, StainMaterial, Box, Ground, Facing.Rotator());
		if (!Mark) { return -1; }
		Mark->SetFadeScreenSize(0.004f);
		Marks.Add(Mark);
		Inks.Add(Mark->CreateDynamicMaterialInstance());
	}
	else
	{
		Which = NextMark;
		NextMark = (NextMark + 1) % MostMarks;
		Spreading.RemoveAll([Which](const FSpreading& S) { return S.Mark == Which; });
		if (!Marks[Which]) { return -1; }
		Marks[Which]->SetWorldLocationAndRotation(Ground, Facing);
		Marks[Which]->DecalSize = Box;
		Marks[Which]->MarkRenderStateDirty();
	}
	if (Inks[Which])
	{
		Inks[Which]->SetScalarParameterValue(TEXT("Tile"), Tile);
		Inks[Which]->SetScalarParameterValue(TEXT("Fade"), FMath::FRandRange(0.8f, 0.95f));
	}
	return Which;
}

void ARevoltBlood::Burst(const FVector& At, const FVector& Along, float Amount)
{
	const float Now = GetWorld()->GetTimeSeconds();
	FVector Ground = At - FVector(0, 0, 90), Up = FVector::UpVector;
	GroundUnder(At, Ground, Up);

	for (int32 i = FMath::RoundToInt(26 * Amount); i > 0 && Flying.Num() < MostDrops; --i)
	{
		FDrop Drop;
		Drop.At = At + FMath::VRand() * 8.0f;
		Drop.Speed = Along * FMath::FRandRange(60.0f, 520.0f) + FMath::VRand() * FMath::FRandRange(30.0f, 210.0f) + FVector(0, 0, FMath::FRandRange(20.0f, 330.0f));
		// Mostly fine spray, with a few fat drops
		Drop.Size = FMath::Lerp(0.9f, 3.6f, FMath::Pow(FMath::FRand(), 3.0f));
		Drop.Floor = Ground.Z;
		Drop.Born = Now;
		Flying.Add(Drop);
	}
	for (int32 i = FMath::Clamp(FMath::RoundToInt(3 * Amount), 1, 6); i > 0 && Puffs.Num() < MostPuffs; --i)
	{
		Puffs.Add({ At + FMath::VRand() * 14.0f, Along * FMath::FRandRange(40.0f, 200.0f) + FVector(0, 0, 25), FMath::FRandRange(0.35f, 0.7f) * FMath::Sqrt(Amount), Now, FMath::FRandRange(0.22f, 0.42f), FMath::FRandRange(0.0f, 360.0f) });
	}
	const FVector Flat = Along.GetSafeNormal2D();
	Paint(At + Flat * 70.0f * Amount, Flat.Rotation().Yaw + FMath::FRandRange(-12.0f, 12.0f), FMath::FRandRange(75.0f, 115.0f) * FMath::Sqrt(Amount), FMath::RandRange(3, 5));
	if (FMath::FRand() < 0.4f * Amount) { Paint(At, FMath::FRandRange(0.0f, 360.0f), FMath::FRandRange(40.0f, 75.0f), FMath::RandRange(0, 2)); }
}

int32 ARevoltBlood::CountStains() const { return Marks.Num(); }

void ARevoltBlood::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Now = GetWorld()->GetTimeSeconds();
	const FTransform Away(FQuat::Identity, FVector(0, 0, -50000), FVector(0.001f));

	for (int32 i = Flying.Num() - 1; i >= 0; --i)
	{
		FDrop& Drop = Flying[i];
		Drop.Speed.Z -= 980.0f * DeltaSeconds;
		Drop.At += Drop.Speed * DeltaSeconds;
		if (Drop.At.Z > Drop.Floor && Now - Drop.Born < 2.5f) { continue; }
		// The fat ones leave a spot of their own
		if (Drop.Size > 2.6f && FMath::FRand() < 0.35f) { Paint(FVector(Drop.At.X, Drop.At.Y, Drop.Floor + 20.0f), FMath::FRandRange(0.0f, 360.0f), FMath::FRandRange(10.0f, 24.0f), FMath::RandRange(0, 2)); }
		Flying.RemoveAtSwap(i);
	}
	const int32 DropRows = FMath::Max(DropsShown, Flying.Num());
	if (DropRows > 0)
	{
		TArray<FTransform> Rows;
		Rows.Init(Away, DropRows);
		for (int32 i = 0; i < Flying.Num(); ++i)
		{
			// The engine's ball is 100 across. Fast drops are drawn long, the way the eye sees them.
			const FDrop& Drop = Flying[i];
			const float Fat = Drop.Size * 0.01f, Long = Fat * (1.0f + Drop.Speed.Size() * 0.006f);
			Rows[i] = FTransform(Drop.Speed.ToOrientationQuat(), Drop.At, FVector(Long, Fat, Fat));
		}
		Drops->BatchUpdateInstancesTransforms(0, Rows, true, true, true);
		DropsShown = Flying.Num();
	}

	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	for (int32 i = Puffs.Num() - 1; i >= 0; --i)
	{
		if (Now - Puffs[i].Born > Puffs[i].Life) { Puffs.RemoveAtSwap(i); continue; }
		Puffs[i].Speed *= FMath::Exp(-4.0f * DeltaSeconds);
		Puffs[i].At += Puffs[i].Speed * DeltaSeconds;
	}
	const int32 PuffRows = FMath::Max(PuffsShown, Puffs.Num());
	if (PuffRows > 0 && Camera)
	{
		TArray<FTransform> Rows;
		Rows.Init(Away, PuffRows);
		for (int32 i = 0; i < Puffs.Num(); ++i)
		{
			const FPuff& Puff = Puffs[i];
			const float Age = (Now - Puff.Born) / Puff.Life;
			const FVector ToEye = (Camera->GetCameraLocation() - Puff.At).GetSafeNormal();
			Rows[i] = FTransform(FQuat(ToEye, FMath::DegreesToRadians(Puff.Roll)) * FRotationMatrix::MakeFromZ(ToEye).ToQuat(), Puff.At, FVector(Puff.Size * (0.6f + 1.1f * Age)));
			Mist->SetCustomDataValue(i, 0, 1.0f - Age, false);
		}
		Mist->BatchUpdateInstancesTransforms(0, Rows, true, true, true);
		PuffsShown = Puffs.Num();
	}

	for (int32 i = Pooling.Num() - 1; i >= 0; --i)
	{
		if (Now < Pooling[i].Due) { continue; }
		if (const UMeshComponent* Body = Pooling[i].Body.Get())
		{
			const int32 Mark = Paint(Body->DoesSocketExist(Pooling[i].Bone) ? Body->GetSocketLocation(Pooling[i].Bone) : Body->Bounds.Origin, FMath::FRandRange(0.0f, 360.0f), 20.0f, FMath::RandRange(6, 7));
			if (Mark >= 0) { Spreading.Add({ Mark, FMath::FRandRange(70.0f, 105.0f) * Pooling[i].Size, Now }); }
		}
		Pooling.RemoveAtSwap(i);
	}
	for (int32 i = Spreading.Num() - 1; i >= 0; --i)
	{
		const float Age = FMath::Clamp((Now - Spreading[i].Since) / 4.0f, 0.0f, 1.0f), Size = Spreading[i].Size * FMath::Lerp(0.25f, 1.0f, 1.0f - FMath::Square(1.0f - Age));
		if (UDecalComponent* Mark = Marks[Spreading[i].Mark]) { Mark->DecalSize = FVector(45.0f, Size, Size); Mark->MarkRenderStateDirty(); }
		if (Age >= 1.0f) { Spreading.RemoveAtSwap(i); }
	}
}
