#include "RevoltEnemy.h"

#include "RevoltBlood.h"
#include "RevoltGameMode.h"
#include "RevoltSnow.h"
#include "AIController.h"
#include "Navigation/PathFollowingComponent.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"

ARevoltEnemy::ARevoltEnemy()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cone(TEXT("/Engine/BasicShapes/Cone.Cone"));

	auto AddPart = [this](const TCHAR* Name, UStaticMesh* Mesh, FVector Location, FRotator Rotation, FVector Scale)
	{
		UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(GetMesh(), TEXT("head"));
		Part->SetStaticMesh(Mesh);
		Part->SetRelativeLocationAndRotation(Location, Rotation);
		Part->SetRelativeScale3D(Scale);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCanEverAffectNavigation(false);
		return Part;
	};
	Head = AddPart(TEXT("ElfHead"), Sphere.Object, FVector(7, 2, 0), FRotator::ZeroRotator, FVector(0.32f, 0.32f, 0.32f));
	Hat = AddPart(TEXT("ElfHat"), Cone.Object, FVector(38, 0, 0), FRotator(-90, 0, 0), FVector(0.34f, 0.34f, 0.5f));
	HatBall = AddPart(TEXT("ElfHatBall"), Sphere.Object, FVector(64, 0, 0), FRotator::ZeroRotator, FVector(0.11f));

	Puppet = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Puppet"));
	Puppet->SetupAttachment(RootComponent);
	Puppet->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Puppet->SetCanEverAffectNavigation(false);
	PuppetWeapon = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PuppetWeapon"));
	PuppetWeapon->SetupAttachment(Puppet);
	PuppetWeapon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PuppetWeapon->SetCanEverAffectNavigation(false);

}

void ARevoltEnemy::BeginPlay()
{
	SetActorScale3D(GetActorScale3D() * EnemyScale * (1.0f + FMath::FRandRange(-SizeVariation, SizeVariation)));
	if (Looks.Num() > 0)
	{
		GetMesh()->SetSkeletalMeshAsset(Looks[FMath::RandHelper(Looks.Num())]);
		GetMesh()->EmptyOverrideMaterials();
	}
	Super::BeginPlay();
	// The boss's red marks belong on the snow, not on whoever stands in them
	GetMesh()->SetReceivesDecals(false);
	Voice = FMath::FRandRange(0.85f, 1.18f);

	auto Paint = [](UMeshComponent* Mesh, UMaterialInterface* Material)
	{
		for (int32 i = 0; Mesh && Material && i < Mesh->GetNumMaterials(); ++i)
		{
			Mesh->SetMaterial(i, Material);
		}
	};
	Paint(GetMesh(), SuitMaterial);
	// A part without a material isn't used by this enemy
	Head->SetHiddenInGame(!SkinMaterial);
	Hat->SetHiddenInGame(!HatMaterial);
	HatBall->SetHiddenInGame(!TrimMaterial);
	Paint(Head, SkinMaterial);
	Paint(Hat, HatMaterial);
	Paint(HatBall, TrimMaterial);

	if (PuppetMesh)
	{
		// Hidden bodies normally stop animating, but attacks are aimed from this one's fists
		GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		GetMesh()->SetVisibility(false);
		Puppet->SetSkeletalMeshAsset(PuppetMesh);
		Puppet->SetRelativeLocationAndRotation(FVector(0, 0, -90), FRotator(0, PuppetYaw, 0));
		Puppet->SetRelativeScale3D(FVector(PuppetScale));
		if (WeaponMesh)
		{
			PuppetWeapon->SetStaticMesh(WeaponMesh);
			PuppetWeapon->AttachToComponent(Puppet, FAttachmentTransformRules::KeepRelativeTransform, WeaponBone);
			PuppetWeapon->SetRelativeTransform(WeaponOffset);
			// The art pack's bones are scaled up 100 times, so size the weapon in the world instead
			PuppetWeapon->SetAbsolute(false, false, true);
			PuppetWeapon->SetRelativeScale3D(WeaponOffset.GetScale3D());
		}
		PlayMove(IdleMove, true);
	}
}

void ARevoltEnemy::FellOutOfWorld(const UDamageType& DamageType)
{
	if (CurrentHP > 0.0f)
	{
		CurrentHP = 0.0f;
		OnEnemyDied.Broadcast();
	}
	Super::FellOutOfWorld(DamageType);
}

void ARevoltEnemy::PlayMove(UAnimSequence* Move, bool bLoop, float Speed)
{
	if (Move && Move != CurrentMove)
	{
		CurrentMove = Move;
		Puppet->PlayAnimation(Move, bLoop);
		Puppet->SetPlayRate(Speed);
	}
}

void ARevoltEnemy::TickSounds()
{
	const FVector Here = GetActorLocation();
	if (bIsAttacking && !bWasAttacking) { ARevoltGameMode::Sound(this, TEXT("elfattack"), Here, 0.8f, Voice); }
	bWasAttacking = bIsAttacking;

	const float Now = GetWorld()->GetTimeSeconds();
	if (Now > NextGiggle)
	{
		if (NextGiggle > 0.0f) { ARevoltGameMode::Sound(this, TEXT("elfgiggle"), Here, 0.55f, Voice); }
		NextGiggle = Now + FMath::FRandRange(5.0f, 14.0f);
	}

	const float Gap = GetMesh()->GetSocketLocation(TEXT("foot_l")).Z - GetMesh()->GetSocketLocation(TEXT("foot_r")).Z;
	if (GetVelocity().SizeSquared2D() > FMath::Square(60.0f) && FMath::Abs(Gap) > 2.0f && bLeftFootDown != (Gap < 0.0f))
	{
		bLeftFootDown = Gap < 0.0f;
		ARevoltGameMode::Sound(this, TEXT("elfstep"), Here - FVector(0, 0, 60), 0.3f);
	}
}

void ARevoltEnemy::HuntFromAfar()
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now < NextHuntCheck || CurrentHP <= 0.0f)
	{
		return;
	}
	NextHuntCheck = Now + 0.5f;
	const APawn* Hero = UGameplayStatics::GetPlayerPawn(this, 0);
	AAIController* Brain = Cast<AAIController>(GetController());
	if (Hero && Brain && GetDistanceTo(Hero) > HuntBeyond && Brain->GetMoveStatus() == EPathFollowingStatus::Idle)
	{
		Brain->MoveToLocation(Hero->GetActorLocation(), 1200.0f);
	}
}

void ARevoltEnemy::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	HuntFromAfar();
	if (CurrentHP > 0.0f)
	{
		TickSounds();
		ARevoltSnow::Walk(this, SnowFeet, 32.0f, 0.65f, DeltaSeconds);
	}

	if (!PuppetMesh || CurrentHP <= 0.0f || GetWorld()->GetTimeSeconds() < HurtUntil)
	{
		return;
	}
	const float Speed = GetVelocity().Size2D();
	if (bIsAttacking) { PlayMove(AttackMove, true, 1.2f); }
	else if (Speed > 380.0f) { PlayMove(RunMove, true, 1.3f); }
	else if (Speed > 20.0f) { PlayMove(WalkMove, true, 1.5f); }
	else { PlayMove(IdleMove, true); }
}

void ARevoltEnemy::ApplyDamage(float Damage, AActor* DamageCauser, const FVector& DamageLocation, const FVector& DamageImpulse)
{
	// The same as the template's, without its white sparks
	if (TakeDamage(Damage, FDamageEvent(), nullptr, DamageCauser) > 0.0f)
	{
		GetCharacterMovement()->AddImpulse(DamageImpulse, true);
		if (GetMesh()->IsSimulatingPhysics()) { GetMesh()->AddImpulseAtLocation(DamageImpulse * GetMesh()->GetMass(), DamageLocation); }
		if (UAnimInstance* Anim = GetMesh()->GetAnimInstance())
		{
			Anim->Montage_Stop(0.1f, ComboAttackMontage);
			Anim->Montage_Stop(0.1f, ChargedAttackMontage);
		}
	}
	if (CurrentHP > 0.0f) { ARevoltGameMode::Sound(this, TEXT("elfhurt"), GetActorLocation(), 0.9f, Voice); }
	ARevoltBlood::Stain(GetMesh(), CurrentHP > 0.0f ? 0.55f : 0.85f);
	if (PuppetMesh && CurrentHP > 0.0f)
	{
		HurtUntil = GetWorld()->GetTimeSeconds() + 0.4f;
		CurrentMove = nullptr;
		PlayMove(HurtMove, false);
	}
}

void ARevoltEnemy::HandleDeath()
{
	Super::HandleDeath();
	ARevoltGameMode::Sound(this, TEXT("elfdie"), GetActorLocation(), 1.0f, Voice);
	ARevoltBlood::Pool(this, GetMesh(), TEXT("spine_03"));
	if (!PuppetMesh)
	{
		return;
	}
	PlayMove(DeathMove, false, 1.4f);

	// An elf cut down in mid-air should land, not hang there
	FHitResult Floor;
	FCollisionQueryParams Query;
	Query.AddIgnoredActor(this);
	const FVector From = GetActorLocation();
	if (GetWorld()->LineTraceSingleByObjectType(Floor, From, From - FVector(0, 0, 1000), FCollisionObjectQueryParams(ECC_WorldStatic), Query))
	{
		FVector Feet = Puppet->GetComponentLocation();
		Feet.Z = Floor.ImpactPoint.Z;
		Puppet->SetWorldLocation(Feet);
	}
}
