#include "RevoltSnow.h"

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

ARevoltSnow::ARevoltSnow()
{
	PrimaryActorTick.bCanEverTick = true;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Flurry(TEXT("/Game/Revolt/VFX/SM_Snowflakes.SM_Snowflakes"));
	static ConstructorHelpers::FObjectFinder<UTexture2D> BootShape(TEXT("/Game/Revolt/VFX/T_Boot.T_Boot"));
	static ConstructorHelpers::FObjectFinder<UTextureRenderTarget2D> Ground(TEXT("/Game/Revolt/VFX/T_Tracks.T_Tracks"));
	Boot = BootShape.Object;
	Tracks = Ground.Object;
	Flakes = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Flakes"));
	RootComponent = Flakes;
	Flakes->SetStaticMesh(Flurry.Object);
	Flakes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Flakes->SetCastShadow(false);
	Flakes->SetReceivesDecals(false);
	Flakes->SetCanEverAffectNavigation(false);
	Flakes->bAffectDynamicIndirectLighting = false;
	Flakes->bAffectDistanceFieldLighting = false;
}

void ARevoltSnow::BeginPlay()
{
	Super::BeginPlay();
	Sky = Flakes->CreateDynamicMaterialInstance(0);
	Amount = Calm;
	Blow = Breeze;
	if (Tracks) { UKismetRenderingLibrary::ClearRenderTarget2D(this, Tracks, FLinearColor::Black); }
}

ARevoltSnow* ARevoltSnow::Find(const UObject* From)
{
	UWorld* World = From ? From->GetWorld() : nullptr;
	if (!World || !World->IsGameWorld() || World->bIsTearingDown) { return nullptr; }
	TActorIterator<ARevoltSnow> It(World);
	return It ? *It : World->SpawnActor<ARevoltSnow>();
}

void ARevoltSnow::SetStorm(const UObject* From, bool bOn)
{
	if (ARevoltSnow* Snow = Find(From)) { Snow->bStorm = bOn; }
}

void ARevoltSnow::Press(const UObject* From, const FVector& Foot, const FVector& Along, float Length, float Depth, bool bLeft)
{
	if (ARevoltSnow* Snow = Find(From)) { Snow->Waiting.Add({ FVector2D(Foot), static_cast<float>(Along.Rotation().Yaw), Length, Depth, bLeft }); }
}

void ARevoltSnow::Walk(const ACharacter* Who, FSnowFeet& Feet, float Length, float Depth, float DeltaSeconds)
{
	if (!Who->GetCharacterMovement()->IsMovingOnGround()) { return; }
	WalkBody(Who->GetMesh(), Feet, Who->GetActorScale3D().X, Who->GetActorLocation().Z - Who->GetSimpleCollisionHalfHeight(), Who->GetActorForwardVector(), Length, Depth, DeltaSeconds);
}

void ARevoltSnow::WalkBody(const USkeletalMeshComponent* Body, FSnowFeet& Feet, float Size, float Floor, const FVector& Forward, float Length, float Depth, float DeltaSeconds)
{
	if (DeltaSeconds <= 0.0f) { return; }
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const FVector Ball = Body->GetSocketLocation(Side ? TEXT("ball_r") : TEXT("ball_l"));
		const float Speed = FVector::Dist(Ball, Feet.Was[Side]) / DeltaSeconds, High = (Ball.Z - Floor) / Size;
		Feet.Was[Side] = Ball;
		if (Feet.bDown[Side])
		{
			// Lifted, or dragged along
			if (High > 14.0f || Speed > 260.0f * Size) { Feet.bDown[Side] = false; }
			continue;
		}
		if (High > 11.0f || Speed > 150.0f * Size) { continue; }
		Feet.bDown[Side] = true;
		const FVector Ankle = Body->GetSocketLocation(Side ? TEXT("foot_r") : TEXT("foot_l"));
		FVector Along = (Ball - Ankle).GetSafeNormal2D();
		if (Along.IsNearlyZero()) { Along = Forward; }
		// The ball of the foot is a fifth of the way forward from the middle of the boot
		Press(Body, Ball - Along * Length * Size * 0.2f, Along, Length * Size, Depth, Side == 0);
	}
}

void ARevoltSnow::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Now = GetWorld()->GetTimeSeconds();

	// Slow swells with shorter gusts on top, turning a little as they go
	const float Swell = 0.62f + 0.38f * FMath::Sin(Now * 0.21f), Gust = FMath::Square(FMath::Max(0.0f, FMath::PerlinNoise1D(Now * 0.33f))) * 2.6f;
	const float Wanted = (bStorm ? Gale : Breeze) * (Swell + Gust);
	Blow = FMath::FInterpTo(Blow, Wanted, DeltaSeconds, 1.2f);
	Amount = FMath::FInterpTo(Amount, bStorm ? 1.0f : Calm, DeltaSeconds, 0.6f);
	const float Heading = 0.55f + 0.5f * FMath::PerlinNoise1D(Now * 0.07f + 40.0f);
	const FVector Wind(FMath::Cos(Heading) * Blow, FMath::Sin(Heading) * Blow, 0.0f);
	Drift += Wind * DeltaSeconds;
	if (Sky)
	{
		Sky->SetVectorParameterValue(TEXT("Drift"), FLinearColor(Drift.X, Drift.Y, 0.0f, Now));
		Sky->SetVectorParameterValue(TEXT("Wind"), FLinearColor(Wind.X, Wind.Y, 0.0f, Amount));
	}

	const bool bFill = Now > NextFill;
	if (!Tracks || !Boot || (Waiting.IsEmpty() && !bFill)) { return; }
	UCanvas* Canvas = nullptr;
	FVector2D Size;
	FDrawToRenderTargetContext Context;
	UKismetRenderingLibrary::BeginDrawCanvasToRenderTarget(this, Tracks, Canvas, Size, Context);
	if (!Canvas) { return; }
	if (bFill)
	{
		// The picture holds whole steps of 1/255, so it is filled seldom and visibly rather than often and not at all
		const float Every = 5.0f;
		NextFill = Now + Every;
		Canvas->K2_DrawTexture(nullptr, FVector2D::ZeroVector, Size, FVector2D::ZeroVector, FVector2D::UnitVector, FLinearColor(0, 0, 0, 2.3f * Every / FillTime), BLEND_Translucent);
	}
	const float Dots = Size.X / Covered;
	for (const FPress& Foot : Waiting)
	{
		const FVector2D At = (Foot.At + FVector2D(Covered * 0.5f)) * Dots;
		if (At.X < 0 || At.Y < 0 || At.X > Size.X || At.Y > Size.Y) { continue; }
		// The stamp shows a boot with its rim, 1.6 boot lengths long and 0.8 wide, toe to the right
		const FVector2D Box = FVector2D(1.6f, 0.8f) * Foot.Length * Dots;
		Canvas->K2_DrawTexture(Boot, At - Box * 0.5f, Box, FVector2D(0, Foot.bLeft ? 1 : 0), FVector2D(1, Foot.bLeft ? -1 : 1), FLinearColor(Foot.Depth, Foot.Depth, 0.0f, 1.0f), BLEND_Translucent, Foot.Yaw);
	}
	UKismetRenderingLibrary::EndDrawCanvasToRenderTarget(this, Context);
	Waiting.Reset();
}
