#include "RevoltFilm.h"

#include "RevoltBlood.h"
#include "CineCameraComponent.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "HAL/IConsoleManager.h"
#include "HalloweenRevolt.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"
#include <fcntl.h>
#include <unistd.h>

ARevoltExtra::ARevoltExtra()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Feet"));
	Body = CreateDefaultSubobject<URevoltBody>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	Body->SetRelativeRotation(FRotator(0, -90, 0));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Body->SetReceivesDecals(false);
	Held = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Held"));
	Held->SetupAttachment(Body, TEXT("hand_r"));
	Held->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Held->SetReceivesDecals(false);
	FaceGlow = CreateDefaultSubobject<UPointLightComponent>(TEXT("FaceGlow"));
	FaceGlow->SetupAttachment(Body, TEXT("head"));
	FaceGlow->SetRelativeLocation(FVector(10, 45, 0));
	FaceGlow->SetIntensityUnits(ELightUnits::Candelas);
	FaceGlow->SetIntensity(0.0f);
	FaceGlow->SetLightColor(FLinearColor(1.0f, 0.52f, 0.2f));
	FaceGlow->SetAttenuationRadius(420.0f);
	FaceGlow->SetCastShadows(false);
}

void ARevoltExtra::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Pose();
}

void ARevoltExtra::BeginPlay()
{
	Super::BeginPlay();
	Pose();
}

void ARevoltExtra::Pose()
{
	auto About = [](const FVector& Axis, float Degrees) { return FQuat(Axis, FMath::DegreesToRadians(Degrees)); };
	Body->bHoldRoot = bHoldRoot;
	Body->Tool = Held;
	Body->ShowMove(Held->GetStaticMesh() ? Grip : ERevoltMove::None, GripTime);
	Body->Turns.Reset();
	Body->Turns.Emplace(TEXT("spine_02"), About(FVector::XAxisVector, -Lean));
	Body->Turns.Emplace(TEXT("upperarm_l"), About(FVector::XAxisVector, RaiseLeft) * About(FVector::YAxisVector, -ArmsOut));
	Body->Turns.Emplace(TEXT("upperarm_r"), About(FVector::XAxisVector, RaiseRight) * About(FVector::YAxisVector, ArmsOut));
	Body->Turns.Emplace(TEXT("head"), About(FVector::ZAxisVector, -Turn) * About(FVector::XAxisVector, -Nod) * About(FVector::YAxisVector, Tilt));

	Body->SetVisibility(!bGhost);
	Held->SetVisibility(!bGhost);
	// Only the scarecrow's paint has a fire in it
	FLinearColor Fire;
	UMaterialInterface* Look = Body->GetMaterial(0);
	if (Look && Look->GetVectorParameterValue(FHashedMaterialParameterInfo(TEXT("GlowColor")), Fire))
	{
		if (!Paint) { Paint = Body->CreateDynamicMaterialInstance(0); }
		if (Paint) { Paint->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(14.0f, 4.2f, 0.6f) * FMath::Max(Glow, 0.0f)); }
		FaceGlow->SetIntensity(bGhost ? 0.0f : 3.0f * Spill * FMath::Max(Glow, 0.0f));
	}
	if (Wet != ShownWet) { ShownWet = Wet; ARevoltBlood::Stain(Body, Wet); }
	if (BladeWet != ShownBlade) { ShownBlade = BladeWet; ARevoltBlood::Stain(Held, BladeWet, 1.5f); }
}

void ARevoltExtra::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Pose();
	const FVector Now = GetActorLocation();
	// A jump to a new place is a new shot, not a stride
	if (bLeavesPrints && GetWorld()->IsGameWorld() && FVector::Dist(Now, Was) < 100.0f)
	{
		ARevoltSnow::WalkBody(Body, Feet, GetActorScale3D().X, Now.Z, GetActorForwardVector(), BootLength, 0.9f, DeltaSeconds);
	}
	Was = Now;
}

ARevoltLens::ARevoltLens(const FObjectInitializer& Init) : Super(Init)
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
}

void ARevoltLens::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	GetCineCameraComponent()->FocusSettings.ManualFocusDistance = Focus;
}

ARevoltFilmSet::ARevoltFilmSet()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ARevoltFilmSet::BeginPlay()
{
	Super::BeginPlay();
	UWorld* World = GetWorld();
	if (!TActorIterator<ARevoltSnow>(World)) { World->SpawnActor<ARevoltSnow>(); }
	if (!TActorIterator<ARevoltBlood>(World)) { World->SpawnActor<ARevoltBlood>(); }
	float Next = 0.0f;
	bool bLeft = false;
	for (int32 i = 1; i < Trail.Num(); ++i)
	{
		const FVector Way = (Trail[i] - Trail[i - 1]).GetSafeNormal2D(), Side(-Way.Y, Way.X, 0.0f);
		const float Long = FVector::Dist2D(Trail[i], Trail[i - 1]);
		for (; Next < Long; Next += Stride * FMath::FRandRange(0.93f, 1.07f), bLeft = !bLeft)
		{
			ARevoltSnow::Press(this, Trail[i - 1] + Way * Next + Side * (bLeft ? -9.0f : 9.0f), Way.RotateAngleAxis(bLeft ? -7.0f : 7.0f, FVector::UpVector), TrailBoot, 0.95f, bLeft);
		}
		Next -= Long;
	}
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (It->IsA<ARevoltExtra>()) { continue; }
		const FVector Away = It->GetActorLocation();
		if (ULightComponent* Light = It->FindComponentByClass<UPointLightComponent>())
		{
			// Lights that belong to the set only: the film's own lamps come and go with their shot
			if (Light->GetOwner()->HasAnyFlags(RF_WasLoaded)) { Lights.Add({ Light, Light->Intensity, Away }); }
		}
		if (const AStaticMeshActor* Prop = Cast<AStaticMeshActor>(*It))
		{
			UStaticMeshComponent* Part = Prop->GetStaticMeshComponent();
			for (int32 i = 0; i < Part->GetNumMaterials(); ++i)
			{
				const UMaterialInterface* Old = Part->GetMaterial(i);
				if (!Old || !(Old->GetName().StartsWith(TEXT("MI_Lit")) || Old->GetName().StartsWith(TEXT("MI_LampGlass")))) { continue; }
				float Full = 0.0f;
				if (!Old->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Glow")), Full)) { continue; }
				UMaterialInstanceDynamic* Glass = Part->CreateDynamicMaterialInstance(i);
				Kept.Add(Glass);
				Panes.Add({ Glass, Full, Away });
			}
		}
	}
}

void ARevoltFilmSet::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ARevoltSnow::SetStorm(this, bStorm);
	const float Now = GetWorld()->GetTimeSeconds();
	int32 n = 0;
	auto Bright = [&](const FVector& At)
	{
		const float Away = FVector::Dist2D(At, GetActorLocation());
		// Each fails in its own time, with a last flutter as the dark reaches it
		const float Edge = FMath::Clamp((Away - Dark) / 140.0f, 0.0f, 1.0f), Own = ++n * 17.3f;
		const float Shiver = FMath::Clamp(0.5f + 1.6f * FMath::PerlinNoise1D(Now * 11.0f + Own), 0.0f, 1.0f);
		const float Unsteady = FMath::Max(Flicker, Dark > 0.0f && Edge < 1.0f ? 1.0f : 0.0f);
		return Lamps * (Dark > 0.0f ? Edge : 1.0f) * FMath::Lerp(1.0f, Shiver, Unsteady);
	};
	for (const FLamp& One : Lights) { const float B = Bright(One.At); if (One.Light.IsValid()) { One.Light->SetIntensity(One.Full * B); } }
	n = 0;
	for (const FPane& One : Panes) { const float B = Bright(One.At); if (One.Glass.IsValid()) { One.Glass->SetScalarParameterValue(TEXT("Glow"), One.Full * B); } }
}

bool ARevoltCapture::IsFilming()
{
	static const bool bFilming = FCString::Stristr(FCommandLine::Get(), TEXT("-RevoltFilm=")) != nullptr;
	return bFilming;
}

void ARevoltCapture::BeginPlay()
{
	Super::BeginPlay();
	FString Pipe;
	FParse::Value(FCommandLine::Get(), TEXT("RevoltFilm="), Pipe);
	FParse::Value(FCommandLine::Get(), TEXT("RevoltFilmFrom="), From);
	FParse::Value(FCommandLine::Get(), TEXT("RevoltFilmUntil="), Until);
	File = open(TCHAR_TO_UTF8(*Pipe), O_WRONLY);
	UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT filming to %s: %s"), *Pipe, File >= 0 ? TEXT("open") : TEXT("FAILED"));
	Hook = UGameViewportClient::OnScreenshotCaptured().AddUObject(this, &ARevoltCapture::Take);
}

void ARevoltCapture::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now >= From && Now < Until) { FScreenshotRequest::RequestScreenshot(false); }
	else if (Now >= Until) { FPlatformMisc::RequestExit(false); }
}

void ARevoltCapture::Take(int32 Width, int32 Height, const TArray<FColor>& Dots)
{
	const uint8* Next = reinterpret_cast<const uint8*>(Dots.GetData());
	int64 Left = int64(Dots.Num()) * sizeof(FColor);
	while (File >= 0 && Left > 0)
	{
		const ssize_t Sent = write(File, Next, Left);
		if (Sent <= 0) { UE_LOG(LogHalloweenRevolt, Error, TEXT("REVOLT film pipe broke")); close(File); File = -1; return; }
		Next += Sent;
		Left -= Sent;
	}
	if (Frames++ == 0) { UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT film size %dx%d first=%llu"), Width, Height, GFrameCounter); }
}

void ARevoltCapture::EndPlay(const EEndPlayReason::Type Reason)
{
	UGameViewportClient::OnScreenshotCaptured().Remove(Hook);
	if (File >= 0) { close(File); File = -1; }
	UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT filmed %d frames"), Frames);
	Super::EndPlay(Reason);
}
