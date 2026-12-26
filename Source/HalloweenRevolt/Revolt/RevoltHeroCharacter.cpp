#include "RevoltHeroCharacter.h"

#include "RevoltBlood.h"
#include "RevoltBoss.h"
#include "RevoltEnemy.h"
#include "RevoltGameMode.h"
#include "RevoltGrip.h"
#include "RevoltSnow.h"
#include "RevoltHUD.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/LocalPlayer.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/RootMotionSource.h"
#include "GameFramework/SpringArmComponent.h"
#include "HalloweenRevolt.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "UObject/ConstructorHelpers.h"

URevoltBody* ARevoltHeroCharacter::Holder() const { return CastChecked<URevoltBody>(GetMesh()); }

ARevoltHeroCharacter::ARevoltHeroCharacter(const FObjectInitializer& Init)
	: Super(Init.SetDefaultSubobjectClass<URevoltBody>(ACharacter::MeshComponentName))
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cone(TEXT("/Engine/BasicShapes/Cone.Cone"));

	auto AddPart = [this](const TCHAR* Name, UStaticMesh* Mesh, USceneComponent* Parent, FName Socket, FVector Location, FRotator Rotation, FVector Scale)
	{
		UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(Parent, Socket);
		Part->SetStaticMesh(Mesh);
		Part->SetRelativeLocationAndRotation(Location, Rotation);
		Part->SetRelativeScale3D(Scale);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCanEverAffectNavigation(false);
		return Part;
	};

	// On the mannequin's head bone, X runs up the skull and Y faces forward
	PumpkinHead = AddPart(TEXT("PumpkinHead"), Sphere.Object, GetMesh(), TEXT("head"), FVector(8, 2, 0), FRotator::ZeroRotator, FVector(0.36f, 0.42f, 0.42f));
	WoodParts.Add(AddPart(TEXT("PumpkinStem"), Cylinder.Object, PumpkinHead, NAME_None, FVector(56, 0, 0), FRotator(90, 0, 0), FVector(0.16f, 0.16f, 0.3f)));
	GlowParts.Add(AddPart(TEXT("EyeLeft"), Cone.Object, PumpkinHead, NAME_None, FVector(10, 43, -17), FRotator(-90, 0, 0), FVector(0.2f, 0.12f, 0.24f)));
	GlowParts.Add(AddPart(TEXT("EyeRight"), Cone.Object, PumpkinHead, NAME_None, FVector(10, 43, 17), FRotator(-90, 0, 0), FVector(0.2f, 0.12f, 0.24f)));
	GlowParts.Add(AddPart(TEXT("Grin"), Cube.Object, PumpkinHead, NAME_None, FVector(-18, 42, 0), FRotator::ZeroRotator, FVector(0.1f, 0.12f, 0.5f)));

	// Scythe: a long handle through the right fist with a stepped, curved blade
	UStaticMeshComponent* Handle = AddPart(TEXT("ScytheHandle"), Cylinder.Object, GetMesh(), TEXT("HandGrip_R"), FVector(0, 0, 25), FRotator::ZeroRotator, FVector(0.045f, 0.045f, 1.7f));
	WoodParts.Add(Handle);
	const FVector Unscale(1.0f / 0.045f, 1.0f / 0.045f, 1.0f / 1.7f);
	for (int32 i = 0; i < 4; ++i)
	{
		const float Pitch = -8.0f - 14.0f * i;
		const FVector Centre(0.0f, 14.0f + 24.0f * i, 82.0f - 3.0f * i * i);
		BladeParts.Add(AddPart(*FString::Printf(TEXT("ScytheBlade%d"), i), Cube.Object, Handle, NAME_None, Centre * Unscale, FRotator(0, 0, Pitch),
			FVector(0.02f, 0.3f, 0.15f - 0.03f * i) * Unscale));
	}

	Scythe = AddPart(TEXT("Scythe"), nullptr, GetMesh(), TEXT("hand_r"), FVector::ZeroVector, FRotator::ZeroRotator, FVector::OneVector);

	FaceGlow = CreateDefaultSubobject<UPointLightComponent>(TEXT("FaceGlow"));
	FaceGlow->SetupAttachment(GetMesh(), TEXT("head"));
	FaceGlow->SetRelativeLocation(FVector(10, 45, 0));
	FaceGlow->SetIntensityUnits(ELightUnits::Candelas);
	FaceGlow->SetIntensity(3.0f);
	FaceGlow->SetLightColor(FLinearColor(1.0f, 0.52f, 0.2f));
	FaceGlow->SetAttenuationRadius(320.0f);
	FaceGlow->SetCastShadows(false);

	BackLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("BackLight"));
	BackLight->SetupAttachment(GetCameraBoom());
	// Counted from the camera, which is where the arm puts its children
	BackLight->SetRelativeLocation(FVector(150, 230, 150));
	BackLight->SetIntensityUnits(ELightUnits::Candelas);
	BackLight->SetIntensity(36.0f);
	BackLight->SetLightColor(FLinearColor(0.55f, 0.72f, 1.0f));
	BackLight->SetAttenuationRadius(900.0f);
	BackLight->SetCastShadows(false);
	BackLight->SetLightingChannels(false, true, false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> TrailLook(TEXT("/Game/Revolt/VFX/M_Trail.M_Trail"));
	Trail = AddPart(TEXT("Trail"), Plane.Object, RootComponent, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, FVector(5.0f));
	Trail->SetMaterial(0, TrailLook.Object);
	Trail->SetCastShadow(false);
	Trail->SetVisibility(false);

	static ConstructorHelpers::FObjectFinder<UAnimSequence> First(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01.MM_Attack_01"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> Second(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_02.MM_Attack_02"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> Third(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_03.MM_Attack_03"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> Heavy(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_ChargedAttack.MM_ChargedAttack"));
	WheelClip = First.Object;
	RushClip = Second.Object;
	SplitClip = Heavy.Object;
	FlingClip = First.Object;

	MaxHP = 10.0f;
	MeleeKnockbackImpulse = 420.0f;
	MeleeLaunchImpulse = 220.0f;
	DefaultCameraDistance = 420.0f;
	GetCharacterMovement()->MaxWalkSpeed = 560.0f;
}

void ARevoltHeroCharacter::BeginPlay()
{
	Super::BeginPlay();
	GetMesh()->SetReceivesDecals(false);
	Scythe->SetReceivesDecals(false);
	Scythe->SetLightingChannels(true, true, false);
	GetMesh()->SetLightingChannels(true, true, false);

	// Turn and run the way the arrows point, instead of side-stepping (the blueprint's setting)
	bUseControllerRotationYaw = false;
	GetCharacterMovement()->bUseControllerDesiredRotation = false;
	GetCharacterMovement()->bOrientRotationToMovement = true;
	GetCharacterMovement()->RotationRate = FRotator(0.0f, 720.0f, 0.0f);

	// Hero health is shown on screen, so the floating bar would only repeat it
	if (UWidgetComponent* FloatingBar = FindComponentByClass<UWidgetComponent>())
	{
		FloatingBar->SetHiddenInGame(true);
	}

	auto Paint = [](UMeshComponent* Mesh, UMaterialInterface* Material)
	{
		for (int32 i = 0; Mesh && Material && i < Mesh->GetNumMaterials(); ++i)
		{
			Mesh->SetMaterial(i, Material);
		}
	};
	Paint(GetMesh(), BodyMaterial);
	auto Dress = [&Paint](UStaticMeshComponent* Part, UMaterialInterface* Material)
	{
		Part->SetHiddenInGame(!Material);
		Paint(Part, Material);
	};
	Dress(PumpkinHead, PumpkinMaterial);
	for (UStaticMeshComponent* Part : GlowParts) { Dress(Part, GlowMaterial); }
	for (UStaticMeshComponent* Part : WoodParts) { Dress(Part, WoodMaterial); }
	for (UStaticMeshComponent* Part : BladeParts) { Dress(Part, BladeMaterial); }
	if (ScytheMesh)
	{
		Scythe->SetStaticMesh(ScytheMesh);
		// A blueprint made earlier may still remember the old socket
		Scythe->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, TEXT("hand_r"));
		Holder()->Tool = Scythe;
		Holder()->Swing(ERevoltMove::Carry);
	}

	TrailPaint = Trail->CreateDynamicMaterialInstance(0);

	// Capturing the mouse at launch can swing the camera, so settle it just after
	FTimerHandle Settle;
	GetWorldTimerManager().SetTimer(Settle, this, &ARevoltHeroCharacter::LevelCamera, 0.4f, false);

#if !UE_BUILD_SHIPPING
	bBot = FParse::Param(FCommandLine::Get(), TEXT("RevoltBot"));
#endif
}

void ARevoltHeroCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	// The mouse no longer turns the view: its template action is swapped for one that no key triggers
	MouseLookAction = NewObject<UInputAction>(this, TEXT("NoMouseLook"));
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	const APlayerController* PC = Cast<APlayerController>(GetController());
	if (!Input || !PC || !PC->GetLocalPlayer())
	{
		return;
	}

	DodgeAction = NewObject<UInputAction>(this, TEXT("DodgeAction"));
	RestartAction = NewObject<UInputAction>(this, TEXT("RestartAction"));
	RevoltMappings = NewObject<UInputMappingContext>(this, TEXT("RevoltMappings"));
	SlashAction = NewObject<UInputAction>(this, TEXT("SlashAction"));
	RevoltMappings->MapKey(SlashAction, EKeys::SpaceBar);
	RevoltMappings->MapKey(DodgeAction, EKeys::LeftShift);
	RevoltMappings->MapKey(DodgeAction, EKeys::RightShift);
	RevoltMappings->MapKey(DodgeAction, EKeys::Gamepad_FaceButton_Right);
	RevoltMappings->MapKey(RestartAction, EKeys::R);
	RevoltMappings->MapKey(RestartAction, EKeys::Gamepad_Special_Right);

	// These also work while the game is paused
	auto Always = [this](const TCHAR* Name) { UInputAction* Action = NewObject<UInputAction>(this, Name); Action->bTriggerWhenPaused = true; return Action; };
	MenuAction = Always(TEXT("MenuAction"));
	MenuClickAction = Always(TEXT("MenuClickAction"));
	QuitAction = Always(TEXT("QuitAction"));
	RevoltMappings->MapKey(MenuAction, EKeys::Escape);
	RevoltMappings->MapKey(MenuAction, EKeys::P);
	RevoltMappings->MapKey(MenuAction, EKeys::Gamepad_Special_Left);
	RevoltMappings->MapKey(QuitAction, EKeys::Q);
	MenuMappings = NewObject<UInputMappingContext>(this, TEXT("MenuMappings"));
	MenuMappings->MapKey(MenuClickAction, EKeys::LeftMouseButton);
	MenuUpAction = Always(TEXT("MenuUpAction"));
	MenuDownAction = Always(TEXT("MenuDownAction"));
	MenuEnterAction = Always(TEXT("MenuEnterAction"));
	for (const FKey& Key : { EKeys::Up, EKeys::W, EKeys::Gamepad_DPad_Up }) { MenuMappings->MapKey(MenuUpAction, Key); }
	for (const FKey& Key : { EKeys::Down, EKeys::S, EKeys::Gamepad_DPad_Down }) { MenuMappings->MapKey(MenuDownAction, Key); }
	for (const FKey& Key : { EKeys::Enter, EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom }) { MenuMappings->MapKey(MenuEnterAction, Key); }

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
	{
		Subsystem->AddMappingContext(RevoltMappings, 1);
	}

	Input->BindAction(SlashAction, ETriggerEvent::Started, this, &ARevoltHeroCharacter::SlashPressed);
	Input->BindAction(SlashAction, ETriggerEvent::Triggered, this, &ARevoltHeroCharacter::SlashHeld);
	Input->BindAction(DodgeAction, ETriggerEvent::Started, this, &ARevoltHeroCharacter::Dodge);
	Input->BindAction(RestartAction, ETriggerEvent::Started, this, &ARevoltHeroCharacter::RestartPressed);
	Input->BindAction(MenuAction, ETriggerEvent::Started, this, &ARevoltHeroCharacter::MenuPressed);
	Input->BindAction(MenuClickAction, ETriggerEvent::Started, this, &ARevoltHeroCharacter::MenuClicked);
	Input->BindAction(MenuUpAction, ETriggerEvent::Started, this, &ARevoltHeroCharacter::MenuUp);
	Input->BindAction(MenuDownAction, ETriggerEvent::Started, this, &ARevoltHeroCharacter::MenuDown);
	Input->BindAction(MenuEnterAction, ETriggerEvent::Started, this, &ARevoltHeroCharacter::MenuEnter);
	Input->BindAction(QuitAction, ETriggerEvent::Started, this, &ARevoltHeroCharacter::QuitPressed);
}

void ARevoltHeroCharacter::MapMenuClicks(bool bOn)
{
	const APlayerController* PC = Cast<APlayerController>(GetController());
	UEnhancedInputLocalPlayerSubsystem* Subsystem = PC && PC->GetLocalPlayer() ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()) : nullptr;
	if (!Subsystem) { return; }
	if (bOn) { Subsystem->AddMappingContext(MenuMappings, 2); }
	else { Subsystem->RemoveMappingContext(MenuMappings); }
}

void ARevoltHeroCharacter::MenuPressed()
{
	if (ARevoltGameMode* Mode = GetWorld()->GetAuthGameMode<ARevoltGameMode>())
	{
		Mode->SetMenu(!Mode->IsMenuOpen());
		MapMenuClicks(Mode->IsMenuOpen());
	}
}

static ARevoltHUD* FindHUD(const APawn* Pawn)
{
	const APlayerController* PC = Cast<APlayerController>(Pawn->GetController());
	return PC ? Cast<ARevoltHUD>(PC->GetHUD()) : nullptr;
}

void ARevoltHeroCharacter::ChooseMenuLine(int32 Line)
{
	ARevoltGameMode* Mode = GetWorld()->GetAuthGameMode<ARevoltGameMode>();
	if (Mode && Mode->IsMenuOpen())
	{
		Mode->ChooseMenu(Line);
		MapMenuClicks(Mode->IsMenuOpen());
	}
}

void ARevoltHeroCharacter::MenuClicked() { if (const ARevoltHUD* Display = FindHUD(this)) { ChooseMenuLine(Display->GetHovered()); } }
void ARevoltHeroCharacter::MenuEnter() { if (const ARevoltHUD* Display = FindHUD(this)) { ChooseMenuLine(Display->GetChosen()); } }
void ARevoltHeroCharacter::MenuMove(int32 By) { if (ARevoltHUD* Display = FindHUD(this)) { Display->MoveChoice(By); } }

void ARevoltHeroCharacter::QuitPressed()
{
	const APlayerController* PC = Cast<APlayerController>(GetController());
	ARevoltGameMode* Mode = GetWorld()->GetAuthGameMode<ARevoltGameMode>();
	if (PC && Mode && (PC->IsInputKeyDown(EKeys::LeftCommand) || PC->IsInputKeyDown(EKeys::RightCommand))) { Mode->ChooseMenu(2); }
}

void ARevoltHeroCharacter::TickSteps()
{
	// A step lands when a foot becomes the lower one
	const float Gap = GetMesh()->GetSocketLocation(TEXT("foot_l")).Z - GetMesh()->GetSocketLocation(TEXT("foot_r")).Z;
	if (GetVelocity().SizeSquared2D() < FMath::Square(60.0f) || !GetCharacterMovement()->IsMovingOnGround()) { return; }
	if (FMath::Abs(Gap) > 3.0f && bLeftFootDown != (Gap < 0.0f))
	{
		bLeftFootDown = Gap < 0.0f;
		ARevoltGameMode::Sound(this, TEXT("step"), GetActorLocation() - FVector(0, 0, 90), 0.55f);
	}
}

bool ARevoltHeroCharacter::LeftTitle() const
{
	ARevoltGameMode* GameMode = GetWorld()->GetAuthGameMode<ARevoltGameMode>();
	return GameMode && GameMode->RequestStart();
}

void ARevoltHeroCharacter::LevelCamera()
{
	if (GetController()) { GetController()->SetControlRotation(FRotator(ViewPitch, GetActorRotation().Yaw, 0.0f)); }
}

void ARevoltHeroCharacter::DoMove(float Right, float Forward)
{
	const FVector2D NewSteer = FVector2D(Right, Forward).GetClampedToMaxSize(1.0);
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now - LastSteerTime > 0.1f || FVector2D::DotProduct(NewSteer.GetSafeNormal(), Steer.GetSafeNormal()) < 0.5) { SteerBegan = Now; }
	Steer = NewSteer;
	// An arrow that lands a moment after Space still belongs to that press
	if (Now - PressTime < 0.15f && PressSteer.IsNearlyZero()) { PressSteer = Steer; }
	LastSteerTime = Now;
	// With Space let go, pressing an arrow walks out of the swing. An arrow held all along waits for the blade to land first.
	if (Steer.SizeSquared() > 0.1f && Now - LastSlashTime > 0.25f)
	{
		const bool bFresh = SteerBegan > LastSlashTime, bLanded = LastCutTime > LastSlashTime && Waiting == 0;
		UAnimInstance* Anim = GetMesh()->GetAnimInstance();
		if (Combo != ECombo::None)
		{
			// The spin can simply be walked. A new arrow breaks off the others at once, so a combination never traps the hero in a red mark.
			const bool bBreak = SteerBegan > ComboStart + 0.12f && bFresh;
			if (Combo != ECombo::Wheel && (bBreak || (bLanded && ComboCuts >= 99))) { EndCombo(); }
		}
		else if ((bFresh || bLanded) && Anim && Anim->Montage_IsPlaying(ComboAttackMontage))
		{
			// Presses still waiting count toward the combination
			Chain = FMath::Min(2, Chain + Waiting);
			Waiting = 0;
			Anim->Montage_Stop(0.15f, ComboAttackMontage);
		}
	}
	// A combination goes where it was aimed. Only the spin can be steered.
	if (Combo != ECombo::None && Combo != ECombo::Wheel) { return; }
	Super::DoMove(Right, Forward);
}

void ARevoltHeroCharacter::DoLook(float Yaw, float Pitch)
{
	// Only a gamepad's right stick gets here
	LastLookTime = GetWorld()->GetTimeSeconds();
	Super::DoLook(Yaw, Pitch);
}

void ARevoltHeroCharacter::SlashPressed()
{
	ARevoltGameMode* Mode = GetWorld()->GetAuthGameMode<ARevoltGameMode>();
	LastSlashTime = GetWorld()->GetTimeSeconds();
	if (Mode && Mode->IsOver())
	{
		// A short wait, so slashing as the fight ends doesn't skip the ending
		if (Mode->SecondsInPhase() > 2.5f) { Mode->RequestRestart(); }
		return;
	}
	DoComboAttackStart();
}

void ARevoltHeroCharacter::SlashHeld()
{
	const ARevoltGameMode* Mode = GetWorld()->GetAuthGameMode<ARevoltGameMode>();
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now - LastSlashTime < HoldSlashEvery || !Mode || Mode->IsOver()) { return; }
	LastSlashTime = HeldTime = Now;
}

const ARevoltEnemy* ARevoltHeroCharacter::PickThreat()
{
	// Stays with one elf until another is clearly closer, so the view doesn't flick between two
	const ARevoltEnemy* Best = Threat.IsValid() && Threat->CurrentHP > 0.0f ? Threat.Get() : nullptr;
	float BestDistance = Best ? GetDistanceTo(Best) * 0.7f : TNumericLimits<float>::Max();
	for (TActorIterator<ARevoltEnemy> It(GetWorld()); It; ++It)
	{
		const float Distance = GetDistanceTo(*It);
		if (It->CurrentHP > 0.0f && Distance < BestDistance) { Best = *It; BestDistance = Distance; }
	}
	Threat = Best;
	return Best;
}

void ARevoltHeroCharacter::SteerCamera(float DeltaSeconds)
{
	const ARevoltGameMode* Mode = GetWorld()->GetAuthGameMode<ARevoltGameMode>();
	const float Now = GetWorld()->GetTimeSeconds();
	if (!GetController() || !Mode || Mode->GetPhase() == ERevoltPhase::Title || Now - LastLookTime < 1.5f) { return; }

	FRotator View = GetControlRotation();
	float Wanted = 0.0f;
	if (Now - LastSteerTime < 0.1f)
	{
		Wanted = Steer.X * SteerSpeed;
	}
	else if (const ARevoltEnemy* Elf = PickThreat())
	{
		const float Off = FRotator::NormalizeAxis((Elf->GetActorLocation() - GetActorLocation()).Rotation().Yaw - View.Yaw);
		const float Past = FMath::Max(FMath::Abs(Off) - FindElfSlack, 0.0f);
		Wanted = FMath::Sign(Off) * FMath::Min(Past * 3.0f, FindElfSpeed);
	}
	TurnNow = FMath::FInterpTo(TurnNow, Wanted, DeltaSeconds, 9.0f);
	View.Yaw += TurnNow * DeltaSeconds;
	View.Pitch = FMath::FInterpTo(FRotator::NormalizeAxis(View.Pitch), ViewPitch, DeltaSeconds, 3.0f);
	GetController()->SetControlRotation(View);
}

void ARevoltHeroCharacter::TickCamera(float DeltaSeconds)
{
	const ARevoltGameMode* Mode = GetWorld()->GetAuthGameMode<ARevoltGameMode>();
	const bool bBoss = Mode && Mode->GetPhase() == ERevoltPhase::Boss;
	GetCameraBoom()->TargetArmLength = FMath::FInterpTo(GetCameraBoom()->TargetArmLength, bBoss ? BossCameraDistance : DefaultCameraDistance, DeltaSeconds, 1.5f);
	// The light rides with the camera, so it needs more strength from further back
	BackLight->SetIntensity(36.0f * FMath::Square(FMath::Max(GetCameraBoom()->TargetArmLength - 100.0f, 100.0f) / 320.0f));

	if (!RestingCamera) { RestingCamera = GetFollowCamera()->GetRelativeRotation(); }
	ShakeNow = FMath::FInterpTo(ShakeNow, 0.0f, DeltaSeconds, 5.0f);
	const float T = GetWorld()->GetTimeSeconds() * 14.0f;
	const FRotator Jolt(FMath::PerlinNoise1D(T) * 1.6f, FMath::PerlinNoise1D(T + 40.0f) * 1.2f, FMath::PerlinNoise1D(T + 90.0f) * 1.2f);
#if !UE_BUILD_SHIPPING
	// Closer, lower or wider lenses for the trailer: -RevoltArm=cm -RevoltLens=degrees -RevoltLow=cm -RevoltSide=cm
	float Wish = 0.0f;
	if (FParse::Value(FCommandLine::Get(), TEXT("RevoltArm="), Wish)) { GetCameraBoom()->TargetArmLength = Wish; }
	if (FParse::Value(FCommandLine::Get(), TEXT("RevoltLens="), Wish)) { GetFollowCamera()->SetFieldOfView(Wish); }
	if (FParse::Value(FCommandLine::Get(), TEXT("RevoltLow="), Wish)) { GetCameraBoom()->SocketOffset.Z = -Wish; }
	if (FParse::Value(FCommandLine::Get(), TEXT("RevoltSide="), Wish)) { GetCameraBoom()->SocketOffset.Y = Wish; }
#endif
	GetFollowCamera()->SetRelativeRotation(*RestingCamera + Jolt * (ShakeNow < 0.01f ? 0.0f : ShakeNow));
}

void ARevoltHeroCharacter::DoComboAttackStart()
{
	if (LeftTitle())
	{
		LevelCamera();
		return;
	}
	if (!IsAlive()) { return; }
	const float Now = GetWorld()->GetTimeSeconds();
	Waiting = FMath::Min(Waiting + 1, 2);
	PressTime = Now;
	PressSteer = Now - LastSteerTime < 0.12f ? Steer : FVector2D::ZeroVector;
	TrySwing();
}

void ARevoltHeroCharacter::DoChargedAttackStart()
{
	if (!IsAlive() || Combo != ECombo::None) { return; }
	bSwingOpen = false;
	FaceNearestEnemy();
	// Up over the head, and there it waits for the button to be let go
	Holder()->Swing(ERevoltMove::Split);
	Holder()->HoldAt = 0.22f;
	Super::DoChargedAttackStart();
}

void ARevoltHeroCharacter::FaceNearestEnemy()
{
	const ARevoltEnemy* Best = nullptr;
	float BestScore = TNumericLimits<float>::Max();
	// With an arrow held, an elf on that side counts as closer
	const FVector Toward = GetWorld()->GetTimeSeconds() - LastSteerTime < 0.1f ? GetLastMovementInputVector().GetSafeNormal2D() : FVector::ZeroVector;
	for (TActorIterator<ARevoltEnemy> It(GetWorld()); It; ++It)
	{
		const float Distance = GetDistanceTo(*It);
		const float Score = Distance * (1.0f - 0.4f * FVector::DotProduct(Toward, (It->GetActorLocation() - GetActorLocation()).GetSafeNormal2D()));
		if (It->CurrentHP > 0.0f && Distance < AimAssistRange && Score < BestScore)
		{
			Best = *It;
			BestScore = Score;
		}
	}
	if (Best)
	{
		SetActorRotation(FRotator(0.0f, (Best->GetActorLocation() - GetActorLocation()).Rotation().Yaw, 0.0f));
	}
}

void ARevoltHeroCharacter::DoAttackTrace(FName DamageSourceBone)
{
	// The template punches along a line. A scythe cuts everything in a wide arc, once per swing.
	const UAnimInstance* Anim = GetMesh()->GetAnimInstance();
	const bool bCharged = Anim && ChargedAttackMontage && Anim->Montage_IsPlaying(ChargedAttackMontage);
	if (bCharged) { Holder()->HoldAt = -1.0f; }
#if !UE_BUILD_SHIPPING
	UE_LOG(LogHalloweenRevolt, Verbose, TEXT("REVOLT slash %d lands after %.3f"), Chain, GetWorld()->GetTimeSeconds() - SwingStart);
#endif
	ARevoltGameMode::Sound(this, bCharged ? TEXT("heavy") : TEXT("swing"), GetActorLocation(), 0.9f);
	FCut How;
	How.Reach = ScytheReach;
	How.HalfAngle = ScytheHalfAngle;
	How.Damage = MeleeDamage * (bCharged ? ChargedDamageMultiplier : 1.0f);
	How.Push = MeleeKnockbackImpulse * (bCharged ? 1.8f : 1.0f);
	How.Lift = MeleeLaunchImpulse;
	How.Blood = bCharged ? 1.8f : 1.0f;
	How.Pitch = bCharged ? 0.85f : 1.0f;
	if (Cut(How) > 0) { Freeze(HitStopSeconds); Shake(bCharged ? 0.6f : 0.3f); }
}

int32 ARevoltHeroCharacter::Cut(const FCut& How, TSet<AActor*>* Skip)
{
	LastCutTime = GetWorld()->GetTimeSeconds();
	const FVector Centre = GetActorLocation() + GetActorForwardVector() * How.Ahead;
	const float MinDot = FMath::Cos(FMath::DegreesToRadians(How.HalfAngle));

	TArray<FOverlapResult> Overlaps;
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	FCollisionQueryParams Query;
	Query.AddIgnoredActor(this);
	GetWorld()->OverlapMultiByObjectType(Overlaps, Centre, FQuat::Identity, Objects, FCollisionShape::MakeSphere(How.Reach), Query);

#if !UE_BUILD_SHIPPING
	if (!Skip || Skip->IsEmpty()) { ++BotSwings; }
#endif
	TSet<AActor*> Once;
	TSet<AActor*>& AlreadyHit = Skip ? *Skip : Once;
	int32 Count = 0;
	for (const FOverlapResult& Overlap : Overlaps)
	{
		AActor* Target = Overlap.GetActor();
		ICombatDamageable* Damageable = Cast<ICombatDamageable>(Target);
		if (!Damageable || AlreadyHit.Contains(Target)) { continue; }
		const FVector Direction = (Target->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		if (How.HalfAngle < 180.0f && FVector::DotProduct(Direction, GetActorForwardVector()) < MinDot) { continue; }
		AlreadyHit.Add(Target);
		++Count;

		// On the skin of a big target, not deep inside it
		const FVector HitPoint = Target->GetActorLocation() - Direction * FMath::Max(30.0f, Target->GetSimpleCollisionRadius() * 0.8f);
		// A fling throws them sideways, everything else straight back
		const FVector Throw = Combo == ECombo::Fling ? (Direction * 0.35f + GetActorRightVector() * ComboSide).GetSafeNormal2D() : Direction;
		const bool bBody = Target->IsA<ARevoltEnemy>();
		Damageable->ApplyDamage(How.Damage, this, HitPoint, Throw * How.Push + FVector::UpVector * How.Lift);
		ARevoltGameMode::Sound(this, TEXT("slice"), HitPoint, 1.0f, How.Pitch);
		if (bBody)
		{
			ARevoltBlood::Splash(this, HitPoint, Throw + FVector(0, 0, 0.25f), How.Blood);
			++HitRun;
			LastHitTime = LastCutTime;
			Wet = FMath::Min(1.0f, Wet + 0.12f * How.Blood);
			ARevoltBlood::Stain(Scythe, Wet, 1.5f);
		}
		// The template answers a hit with white sparks. Bodies bleed instead.
		else { DealtDamage(How.Damage, HitPoint); }
	}
#if !UE_BUILD_SHIPPING
	BotHits += Count;
#endif
	return Count;
}

void ARevoltHeroCharacter::Freeze(float Seconds)
{
	// A tiny freeze on contact is what makes a swing feel heavy
	if (Seconds <= 0.0f) { return; }
	constexpr float SlowTime = 0.05f;
	UGameplayStatics::SetGlobalTimeDilation(this, SlowTime);
	GetWorldTimerManager().SetTimer(HitStopTimer, this, &ARevoltHeroCharacter::EndHitStop, Seconds * SlowTime, false);
}

const TCHAR* ARevoltHeroCharacter::ComboName(ECombo Which)
{
	static const TCHAR* const Names[] = { TEXT(""), TEXT("REAPER'S WHEEL"), TEXT("GRAVE RUSH"), TEXT("SKULL SPLITTER"), TEXT("BODY FLING") };
	return Names[(int32)Which];
}

bool ARevoltHeroCharacter::IsMidSwing() const
{
	const UAnimInstance* Anim = GetMesh()->GetAnimInstance();
	return Anim && (Anim->Montage_IsPlaying(ComboAttackMontage) || Anim->Montage_IsPlaying(ChargedAttackMontage));
}

bool ARevoltHeroCharacter::IsComboReady() const
{
	return Combo == ECombo::None && Chain >= 2 && GetWorld()->GetTimeSeconds() - SwingStart < ChainWindow;
}

void ARevoltHeroCharacter::CheckCombo()
{
	// The template's own three-hit chain stays off: TrySwing picks what comes next
	bSwingOpen = true;
	TrySwing();
}

void ARevoltHeroCharacter::TrySwing()
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now - PressTime > 1.3f) { Waiting = 0; }
	const bool bWant = Waiting > 0 || Now - HeldTime < 0.3f;
	UAnimInstance* Anim = GetMesh()->GetAnimInstance();
	if (!bWant || !Anim || !IsAlive() || Combo != ECombo::None || (IsMidSwing() && !bSwingOpen)) { return; }
	if (Now - SwingStart > ChainWindow) { Chain = 0; }

	const bool bFromPress = Waiting > 0;
	Waiting = FMath::Max(0, Waiting - 1);
	bSwingOpen = false;
	CachedAttackInputTime = -100.0f;
	if (Chain >= 2)
	{
		// An arrow pressed together with Space counts even if it was let go before the blade was free
		if (!bFromPress || Now - LastSteerTime < 0.12f) { PressSteer = Now - LastSteerTime < 0.12f ? Steer : FVector2D::ZeroVector; }
		StartCombo(PickCombo());
		return;
	}
	FaceNearestEnemy();
	if (Anim->Montage_IsPlaying(ComboAttackMontage)) { NotifyEnemiesOfIncomingAttack(); } else { ComboAttack(); }
	if (ComboSectionNames.IsValidIndex(Chain)) { Anim->Montage_JumpToSection(ComboSectionNames[Chain], ComboAttackMontage); }
	bIsAttacking = true;
	Holder()->Swing(Chain == 0 ? ERevoltMove::SlashLeft : ERevoltMove::SlashRight);
	++Chain;
	SwingStart = Now;
}

ECombo ARevoltHeroCharacter::PickCombo() const
{
	if (PressSteer.SizeSquared() < 0.1f) { return ECombo::Wheel; }
	if (FMath::Abs(PressSteer.X) > FMath::Abs(PressSteer.Y)) { return ECombo::Fling; }
	return PressSteer.Y > 0.0f ? ECombo::Rush : ECombo::Split;
}

void ARevoltHeroCharacter::StartCombo(ECombo NewCombo)
{
	const float Now = GetWorld()->GetTimeSeconds();
	UAnimInstance* Anim = GetMesh()->GetAnimInstance();
	Anim->Montage_Stop(0.05f, ComboAttackMontage);
	// These moves carry the hero themselves, instead of the clip's own lunge
	Anim->SetRootMotionMode(ERootMotionMode::IgnoreRootMotion);
	GetCharacterMovement()->bOrientRotationToMovement = false;

	Combo = LastCombo = NewCombo;
	CombosDone |= 1 << (int32)Combo;
	ComboStart = Now;
	ComboCuts = 0;
	Chain = 0;
	ComboHits.Reset();
	ComboSide = PressSteer.X < 0.0f ? -1.0f : 1.0f;
	FaceNearestEnemy();

	struct FClip { UAnimSequence* Move; float From, Speed; };
	const FClip Clip = Combo == ECombo::Wheel ? FClip{ WheelClip, 0.30f, 0.35f } : Combo == ECombo::Rush ? FClip{ RushClip, 0.25f, 0.7f }
		: Combo == ECombo::Split ? FClip{ SplitClip, 0.72f, 1.05f } : FClip{ FlingClip, 0.22f, 1.0f };
	Anim->PlaySlotAnimationAsDynamicMontage(Clip.Move, TEXT("DefaultSlot"), 0.06f, 0.2f, Clip.Speed, 1, -1.0f, Clip.From);
	Holder()->Swing(Combo == ECombo::Wheel ? ERevoltMove::Wheel : Combo == ECombo::Rush ? ERevoltMove::Rush : Combo == ECombo::Split ? ERevoltMove::Split
		: ComboSide > 0.0f ? ERevoltMove::FlingRight : ERevoltMove::FlingLeft);
	ARevoltGameMode::Sound(this, Combo == ECombo::Wheel ? TEXT("spin") : TEXT("heavy"), GetActorLocation(), 1.0f, Combo == ECombo::Rush ? 1.15f : 1.0f);

	if (Combo == ECombo::Rush)
	{
		// Straight through a line of elves, bent a little toward one that is nearly in the way
		const FRotator View(0.0f, GetControlRotation().Yaw, 0.0f);
		ComboWay = View.RotateVector(FVector(PressSteer.Y, PressSteer.X, 0.0)).GetSafeNormal2D();
		const ARevoltEnemy* Aim = nullptr;
		float Best = 0.64f, Length = RushLength;
		for (TActorIterator<ARevoltEnemy> It(GetWorld()); It; ++It)
		{
			if (It->CurrentHP <= 0.0f) { continue; }
			const FVector To = (It->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			const float Match = FVector::DotProduct(To, ComboWay);
			if (GetDistanceTo(*It) < RushLength + 250.0f && Match > Best) { Best = Match; Aim = *It; }
		}
		if (Aim) { ComboWay = (Aim->GetActorLocation() - GetActorLocation()).GetSafeNormal2D(); }
		for (TActorIterator<ARevoltEnemy> It(GetWorld()); It; ++It)
		{
			if (It->IsA<ARevoltBoss>())
			{
				// He is a wall: stop at his belt, not inside him
				const FVector To = It->GetActorLocation() - GetActorLocation();
				const float Along = FVector::DotProduct(To, ComboWay), Off = FMath::Abs(FVector::CrossProduct(To, ComboWay).Z);
				const float Wide = It->GetSimpleCollisionRadius() + GetSimpleCollisionRadius();
				if (It->CurrentHP > 0.0f && Along > 0.0f && Off < Wide) { Length = FMath::Clamp(Along - Wide - 20.0f, 30.0f, Length); }
				continue;
			}
			GetCapsuleComponent()->IgnoreActorWhenMoving(*It, true);
			PassedThrough.Add(*It);
		}
		SetActorRotation(ComboWay.Rotation());
		TSharedPtr<FRootMotionSource_ConstantForce> Dash = MakeShared<FRootMotionSource_ConstantForce>();
		Dash->InstanceName = TEXT("Rush");
		Dash->AccumulateMode = ERootMotionAccumulateMode::Override;
		Dash->Priority = 5;
		Dash->Duration = 0.34f;
		Dash->Force = ComboWay * Length / 0.34f;
		Dash->FinishVelocityParams.Mode = ERootMotionFinishVelocityMode::ClampVelocity;
		Dash->FinishVelocityParams.ClampVelocity = 250.0f;
		GetCharacterMovement()->ApplyRootMotionSource(Dash);
	}
	else if (Combo == ECombo::Split)
	{
		LaunchCharacter(GetActorForwardVector() * 240.0f + FVector(0, 0, 230), true, true);
	}

	// Flat for the sweeps, on edge for the chop
	const float Wide = Combo == ECombo::Wheel ? 5.6f : Combo == ECombo::Split ? 4.4f : 4.8f;
	Trail->SetRelativeScale3D(FVector(Wide));
	Trail->SetRelativeLocationAndRotation(FVector(Combo == ECombo::Split ? 40 : 0, 0, Combo == ECombo::Split ? 30 : 15), Combo == ECombo::Split ? FRotator(0, 0, 90) : Combo == ECombo::Fling ? FRotator(0, 0, -14.0f * ComboSide) : FRotator::ZeroRotator);
	Trail->SetVisibility(true);
	ShowTrail(0.0f, 0.0f);
#if !UE_BUILD_SHIPPING
	UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT combo %s t=%.2f at=%s frame=%llu"), ComboName(Combo), Now, *GetActorLocation().ToCompactString(), GFrameCounter);
#endif
}

void ARevoltHeroCharacter::ShowTrail(float Head, float Fade)
{
	if (!TrailPaint) { return; }
	TrailPaint->SetScalarParameterValue(TEXT("Head"), Head);
	TrailPaint->SetScalarParameterValue(TEXT("Fade"), Fade);
	TrailPaint->SetScalarParameterValue(TEXT("Way"), Combo == ECombo::Fling ? ComboSide : 1.0f);
	TrailPaint->SetScalarParameterValue(TEXT("Span"), Combo == ECombo::Wheel ? 0.8f : 0.4f);
}

void ARevoltHeroCharacter::TickCombo(float DeltaSeconds)
{
	if (Combo == ECombo::None) { return; }
	const float T = GetWorld()->GetTimeSeconds() - ComboStart;
	// 99 cuts means the blade is done, and an arrow may walk the hero out of the rest
	constexpr int32 Done = 99;
	FCut How;
	float Length = 0.7f;
	// Keep the blade on a target that moves before it lands
	if (ComboCuts == 0 && (Combo == ECombo::Split || Combo == ECombo::Fling)) { FaceNearestEnemy(); }
	switch (Combo)
	{
	case ECombo::Wheel:
	{
		// Two full turns
		Length = 0.72f;
		const float Turn = 2.0f * FMath::InterpEaseInOut(0.0f, 1.0f, FMath::Clamp(T / 0.62f, 0.0f, 1.0f), 1.6f);
		GetMesh()->SetRelativeRotation((FRotator(0.0f, Turn * 360.0f, 0.0f).Quaternion() * MeshStartingTransform.GetRotation()).Rotator());
		ShowTrail(FMath::Frac(Turn), FMath::Clamp(T * 8.0f, 0.0f, 1.0f) * FMath::Clamp((Length - T) * 7.0f, 0.0f, 1.0f));
		if ((ComboCuts == 0 && T > 0.2f) || (ComboCuts == 1 && T > 0.44f))
		{
			How.Reach = 275.0f; How.HalfAngle = 180.0f; How.Push = ComboCuts == 0 ? 60.0f : 620.0f; How.Lift = ComboCuts == 0 ? 60.0f : 260.0f; How.Blood = 1.0f;
			ComboCuts = ComboCuts == 0 ? 1 : Done;
			if (Cut(How) > 0) { Freeze(0.045f); Shake(0.5f); }
		}
		break;
	}
	case ECombo::Rush:
		Length = 0.5f;
		ShowTrail(T * 2.2f, FMath::Clamp(T * 10.0f, 0.0f, 1.0f) * FMath::Clamp((Length - T) * 6.0f, 0.0f, 1.0f));
		if (T < 0.36f)
		{
			How.Reach = 175.0f; How.HalfAngle = 180.0f; How.Damage = 2.0f; How.Push = 330.0f; How.Lift = 330.0f; How.Blood = 1.3f; How.Pitch = 1.1f;
			if (Cut(How, &ComboHits) > 0) { Shake(0.6f); }
		}
		else { ComboCuts = Done; }
		break;
	case ECombo::Split:
		Length = 0.85f;
		ShowTrail(FMath::Lerp(0.55f, 1.05f, FMath::Clamp((T - 0.2f) / 0.25f, 0.0f, 1.0f)), FMath::Clamp((T - 0.18f) * 9.0f, 0.0f, 1.0f) * FMath::Clamp((0.68f - T) * 6.0f, 0.0f, 1.0f));
		if (ComboCuts == 0 && T > 0.42f)
		{
			ComboCuts = Done;
			How.Reach = 215.0f; How.HalfAngle = 180.0f; How.Ahead = 130.0f; How.Damage = 3.0f; How.Push = 260.0f; How.Lift = 520.0f; How.Blood = 2.2f; How.Pitch = 0.75f;
			const int32 Caught = Cut(How);
			ARevoltGameMode::Sound(this, TEXT("slam"), GetActorLocation() + GetActorForwardVector() * 130.0f, 0.55f, 1.35f);
			Shake(1.1f);
			if (Caught > 0) { Freeze(0.1f); }
		}
		break;
	case ECombo::Fling:
		Length = 0.62f;
		ShowTrail(0.5f - ComboSide * 0.5f + ComboSide * FMath::Lerp(-0.4f, 0.4f, FMath::Clamp((T - 0.1f) / 0.24f, 0.0f, 1.0f)), FMath::Clamp((T - 0.08f) * 12.0f, 0.0f, 1.0f) * FMath::Clamp((0.55f - T) * 6.0f, 0.0f, 1.0f));
		if (ComboCuts == 0 && T > 0.24f)
		{
			ComboCuts = Done;
			How.Reach = 265.0f; How.HalfAngle = 115.0f; How.Damage = 2.0f; How.Push = 820.0f; How.Lift = 480.0f; How.Blood = 1.6f; How.Pitch = 0.9f;
			if (Cut(How) > 0) { Freeze(0.07f); Shake(0.7f); }
		}
		break;
	default: break;
	}
	if (T >= Length) { EndCombo(); }
}

void ARevoltHeroCharacter::EndCombo()
{
	if (Combo == ECombo::None) { return; }
	Combo = ECombo::None;
	bIsAttacking = false;
	SwingStart = -100.0f;
	// A finished move brings the scythe back by itself. A broken one goes straight back.
	if (IsAlive() && Holder()->GetMove() != ERevoltMove::Carry && GetWorld()->GetTimeSeconds() - ComboStart < 0.45f) { Holder()->Swing(ERevoltMove::Carry); }
	if (UAnimInstance* Anim = GetMesh()->GetAnimInstance())
	{
		Anim->Montage_Stop(0.2f);
		Anim->SetRootMotionMode(ERootMotionMode::RootMotionFromMontagesOnly);
	}
	GetCharacterMovement()->RemoveRootMotionSource(TEXT("Rush"));
	GetCharacterMovement()->bOrientRotationToMovement = true;
	if (!GetMesh()->IsSimulatingPhysics() || IsAlive()) { GetMesh()->SetRelativeRotation(MeshStartingTransform.GetRotation()); }
	for (const TWeakObjectPtr<AActor>& Elf : PassedThrough) { if (Elf.IsValid()) { GetCapsuleComponent()->IgnoreActorWhenMoving(Elf.Get(), false); } }
	PassedThrough.Reset();
	Trail->SetVisibility(false);
}

void ARevoltHeroCharacter::EndHitStop()
{
	UGameplayStatics::SetGlobalTimeDilation(this, 1.0f);
}

void ARevoltHeroCharacter::Dodge()
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (!IsAlive() || Now - LastDodgeTime < DodgeCooldown || !GetCharacterMovement()->IsMovingOnGround())
	{
		return;
	}
	LastDodgeTime = Now;
	SafeUntilTime = FMath::Max(SafeUntilTime, Now + DodgeSafeTime);

	// Dodging cancels a swing, and forgets the queued one
	EndCombo();
	Waiting = 0;
	Chain = 0;
	if (UAnimInstance* Anim = GetMesh()->GetAnimInstance())
	{
		CachedAttackInputTime = -100.0f;
		Anim->Montage_Stop(0.1f);
		Holder()->Swing(ERevoltMove::Carry);
	}

	FVector Direction = GetLastMovementInputVector().GetSafeNormal2D();
	if (Direction.IsNearlyZero())
	{
		Direction = -GetActorForwardVector();
	}
	ARevoltGameMode::Sound(this, TEXT("dodge"), GetActorLocation(), 0.7f);
	LaunchCharacter(Direction * DodgeSpeed + FVector(0, 0, 120), true, true);
}

float ARevoltHeroCharacter::TakeDamage(float Damage, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	const float Now = GetWorld()->GetTimeSeconds();
	// Elves can't break a combination. The boss can.
	if (Now < SafeUntilTime || (Combo != ECombo::None && !Cast<ARevoltBoss>(DamageCauser)))
	{
		return 0.0f;
	}
	const float Taken = Super::TakeDamage(Damage, DamageEvent, EventInstigator, DamageCauser);
	if (Taken > 0.0f)
	{
		SafeUntilTime = Now + HurtSafeTime;
		HitRun = 0;
		EndCombo();
		if (IsAlive()) { ARevoltGameMode::Sound(this, TEXT("herohurt"), GetActorLocation(), 0.9f); }
	}
	return Taken;
}

void ARevoltHeroCharacter::HandleDeath()
{
	EndCombo();
	Holder()->LetGo();
	Super::HandleDeath();
	ARevoltGameMode::Sound(this, TEXT("herodie"), GetActorLocation(), 1.0f);

	// The game mode decides what happens next, instead of the template's automatic respawn
	GetWorldTimerManager().ClearTimer(RespawnTimer);
	if (ARevoltGameMode* GameMode = GetWorld()->GetAuthGameMode<ARevoltGameMode>())
	{
		GameMode->HeroDied();
	}
}

void ARevoltHeroCharacter::FellOutOfWorld(const UDamageType& DamageType)
{
	// Stay in the level so the player still sees the ending and can press R
	if (IsAlive())
	{
		CurrentHP = 0.0f;
		HandleDeath();
	}
}

void ARevoltHeroCharacter::Heal(float Share)
{
	if (IsAlive()) { CurrentHP = FMath::Min(MaxHP, CurrentHP + MaxHP * Share); }
}

void ARevoltHeroCharacter::RestartPressed()
{
	if (ARevoltGameMode* GameMode = GetWorld()->GetAuthGameMode<ARevoltGameMode>())
	{
		GameMode->RequestRestart();
	}
}

void ARevoltHeroCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (IsAlive())
	{
		TickSteps();
		ARevoltSnow::Walk(this, SnowFeet, 34.0f, 0.9f, DeltaSeconds);
		TickCombo(DeltaSeconds);
		TrySwing();
		Holder()->TickSwing(DeltaSeconds);
		if (HitRun > 0 && SinceHit() > 3.0f) { HitRun = 0; }
		// The snow slowly cleans the blade
		if (Wet > 0.0f) { Wet = FMath::Max(0.0f, Wet - DeltaSeconds * 0.02f); ARevoltBlood::Stain(Scythe, Wet, 1.5f); }
		SteerCamera(DeltaSeconds);
		TickCamera(DeltaSeconds);
	}
#if !UE_BUILD_SHIPPING
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now >= BotNextPhoto && FParse::Param(FCommandLine::Get(), TEXT("RevoltPhotos")))
	{
		float Every = 1.7f;
		FParse::Value(FCommandLine::Get(), TEXT("RevoltPhotoEvery="), Every);
		BotNextPhoto = Now + Every;
		FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("RevoltBot_%03d.png"), FMath::RoundToInt(Now * 10.0f)), true, false);
	}
	if (bBot) { TickBot(DeltaSeconds); }
	if (FParse::Param(FCommandLine::Get(), TEXT("RevoltKeys"))) { TickKeys(); }
#endif
}

#if !UE_BUILD_SHIPPING
void ARevoltHeroCharacter::HoldKey(const FKey& Key, bool bDown)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || HeldKeys.Contains(Key) == bDown) { return; }
	if (bDown) { HeldKeys.Add(Key); } else { HeldKeys.Remove(Key); }
	PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.0f : 0.0f));
}

/** Presses real keys through the player controller, to prove that a person can start, steer, slash and dodge */
void ARevoltHeroCharacter::TickKeys()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	struct FStep { float At; FKey Key; bool bDown; const TCHAR* Say; };
	static const FStep Steps[] = {
		{ 2.0f, EKeys::SpaceBar, true, TEXT("space to start") }, { 2.1f, EKeys::SpaceBar, false, nullptr },
		{ 3.0f, EKeys::Up, true, TEXT("up down") }, { 4.0f, EKeys::Up, false, TEXT("up up") },
		{ 4.2f, EKeys::Right, true, TEXT("right down") }, { 5.2f, EKeys::Right, false, TEXT("right up") },
		{ 5.4f, EKeys::MouseX, true, TEXT("mouse moved") }, { 5.5f, EKeys::Left, true, TEXT("left down") }, { 6.0f, EKeys::Left, false, TEXT("left up") },
		{ 6.2f, EKeys::Down, true, TEXT("down down") }, { 6.6f, EKeys::Down, false, TEXT("down up") },
		{ 6.8f, EKeys::SpaceBar, true, TEXT("tap slash") }, { 6.9f, EKeys::SpaceBar, false, nullptr }, { 8.8f, EKeys::SpaceBar, true, TEXT("hold slash") },
		{ 11.8f, EKeys::SpaceBar, false, TEXT("let go") }, { 13.5f, EKeys::LeftShift, true, TEXT("dodge") }, { 13.6f, EKeys::LeftShift, false, nullptr },
		// Four combinations by tapping: slash, slash, then arrow and slash together. The last ones are tapped fast and slow.
		{ 15.0f, EKeys::SpaceBar, true, TEXT("tap 1") }, { 15.1f, EKeys::SpaceBar, false, nullptr }, { 15.5f, EKeys::SpaceBar, true, nullptr }, { 15.6f, EKeys::SpaceBar, false, nullptr }, { 16.0f, EKeys::SpaceBar, true, TEXT("third, no arrow") }, { 16.1f, EKeys::SpaceBar, false, nullptr },
		{ 18.0f, EKeys::SpaceBar, true, nullptr }, { 18.1f, EKeys::SpaceBar, false, nullptr }, { 18.5f, EKeys::SpaceBar, true, nullptr }, { 18.6f, EKeys::SpaceBar, false, nullptr }, { 19.0f, EKeys::Up, true, nullptr }, { 19.05f, EKeys::SpaceBar, true, TEXT("third, up") }, { 19.15f, EKeys::SpaceBar, false, nullptr }, { 19.3f, EKeys::Up, false, nullptr },
		{ 21.0f, EKeys::SpaceBar, true, nullptr }, { 21.05f, EKeys::SpaceBar, false, nullptr }, { 21.2f, EKeys::SpaceBar, true, nullptr }, { 21.25f, EKeys::SpaceBar, false, nullptr }, { 21.4f, EKeys::Down, true, nullptr }, { 21.42f, EKeys::SpaceBar, true, TEXT("fast third, down") }, { 21.5f, EKeys::SpaceBar, false, nullptr }, { 21.6f, EKeys::Down, false, nullptr },
		{ 24.0f, EKeys::SpaceBar, true, nullptr }, { 24.1f, EKeys::SpaceBar, false, nullptr }, { 24.9f, EKeys::SpaceBar, true, nullptr }, { 25.0f, EKeys::SpaceBar, false, nullptr }, { 26.1f, EKeys::Left, true, nullptr }, { 26.15f, EKeys::SpaceBar, true, TEXT("slow third, left") }, { 26.3f, EKeys::SpaceBar, false, nullptr }, { 26.4f, EKeys::Left, false, nullptr },
		{ 28.0f, EKeys::Invalid, false, TEXT("end") } };
	const float Now = GetWorld()->GetTimeSeconds();
	while (PC && KeyStep < UE_ARRAY_COUNT(Steps) && Now >= Steps[KeyStep].At)
	{
		const FStep& Step = Steps[KeyStep++];
		if (Step.Say)
		{
			const ARevoltGameMode* Mode = GetWorld()->GetAuthGameMode<ARevoltGameMode>();
			UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT keys %s at=%s facing=%.0f view=%.0f phase=%d swings=%d montage=%d"), Step.Say, *GetActorLocation().ToCompactString(), GetActorRotation().Yaw, FRotator::NormalizeAxis(GetControlRotation().Yaw),
				Mode ? (int32)Mode->GetPhase() : -1, BotSwings, GetMesh()->GetAnimInstance() && GetMesh()->GetAnimInstance()->IsAnyMontagePlaying());
		}
		if (!Step.Key.IsValid() && FParse::Param(FCommandLine::Get(), TEXT("RevoltMemory"))) { PC->ConsoleCommand(TEXT("memreport -full")); }
		if (Step.Key == EKeys::MouseX) { PC->InputKey(FInputKeyEventArgs::CreateSimulated(Step.Key, IE_Axis, 300.0f)); }
		else if (Step.Key.IsValid()) { PC->InputKey(FInputKeyEventArgs::CreateSimulated(Step.Key, Step.bDown ? IE_Pressed : IE_Released, Step.bDown ? 1.0f : 0.0f)); }
	}
}

void ARevoltHeroCharacter::TickBot(float DeltaSeconds)
{
	// After an ending, space plays again
	const ARevoltGameMode* Mode = GetWorld()->GetAuthGameMode<ARevoltGameMode>();
	if (Mode && Mode->IsOver()) { HoldKey(EKeys::SpaceBar, Mode->SecondsInPhase() > 3.0f); return; }
	if (!IsAlive() || !GetController()) { return; }

	// Decide only a few times a second, like a person reacting rather than a perfect machine
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now >= BotNextReport)
	{
		BotNextReport = Now + 5.0f;
		FString Line = FString::Printf(TEXT("REVOLT bot t=%.0f clock=%.1f frame=%llu hero=%s hp=%.0f swings=%d hits=%d"), Now, FPlatformTime::Seconds() - GStartTime, GFrameCounter, *GetActorLocation().ToCompactString(), CurrentHP, BotSwings, BotHits);
		for (TActorIterator<ARevoltEnemy> It(GetWorld()); It; ++It)
		{
			Line += FString::Printf(TEXT(" | %s hp=%.0f speed=%.0f mode=%d"), *It->GetActorLocation().ToCompactString(), It->CurrentHP, It->GetVelocity().Size(), (int32)It->GetCharacterMovement()->MovementMode);
		}
		UE_LOG(LogHalloweenRevolt, Display, TEXT("%s"), *Line);
	}
	if (Now < BotNextDecision)
	{
		return;
	}
	BotNextDecision = Now + FMath::FRandRange(0.25f, 0.45f);

	const ARevoltEnemy* Target = nullptr;
	float Closest = TNumericLimits<float>::Max();
	for (TActorIterator<ARevoltEnemy> It(GetWorld()); It; ++It)
	{
		const float Distance = GetDistanceTo(*It);
		if (It->CurrentHP > 0.0f && Distance < Closest) { Target = *It; Closest = Distance; }
	}
	// Only the four arrow keys and space, and the camera steers itself: if this can win, so can a person with those keys
	FVector Way = Target ? Target->GetActorLocation() - GetActorLocation() : FVector::ZeroVector;
	bool bFlee = false, bWait = false;
	const ARevoltBoss* Boss = Mode ? Mode->GetBoss() : nullptr;
	if (Boss && Boss->CurrentHP > 0.0f)
	{
		UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT bossfight t=%.1f heroHP=%.0f swings=%d hits=%d away=%.0f %s"), Now, CurrentHP, BotSwings, BotHits, GetDistanceTo(Boss), *Boss->Describe());
		// -RevoltCareless plays like someone who never looks at the marks
		FVector Away;
		if (!FParse::Param(FCommandLine::Get(), TEXT("RevoltCareless")) && Boss->IsInDanger(GetActorLocation(), Away)) { Way = Away; bFlee = true; }
		else if (!FParse::Param(FCommandLine::Get(), TEXT("RevoltCareless")) && Boss->IsInDanger(GetActorLocation() + Way.GetSafeNormal2D() * 150.0f, Away)) { bWait = true; }
	}
	const float Reach = ScytheReach * 0.8f + (Target ? Target->GetSimpleCollisionRadius() * 0.5f : 0.0f);
	const float Off = FMath::DegreesToRadians(Way.Rotation().Yaw - GetControlRotation().Yaw);
	const bool bWalk = Target && !bWait && (bFlee || Closest > Reach);
	const float Ahead = FMath::Cos(Off), Side = FMath::Sin(Off);
	HoldKey(EKeys::Up, bWalk && Ahead > 0.38f);
	HoldKey(EKeys::Down, bWalk && Ahead < -0.38f);
	HoldKey(EKeys::Right, bWalk && Side > 0.38f);
	HoldKey(EKeys::Left, bWalk && Side < -0.38f);
	HoldKey(EKeys::SpaceBar, Target && !bWalk && !bWait);
	// Two slashes in: hold an arrow, or none, to pick a combination. -RevoltCombo=1..4 always picks the same one.
	if (HeldKeys.Contains(EKeys::SpaceBar) && Chain >= 1 && Combo == ECombo::None)
	{
		int32 Pick = FMath::RandRange(1, 4);
		FParse::Value(FCommandLine::Get(), TEXT("RevoltCombo="), Pick);
		if (Pick == 2) { HoldKey(EKeys::Up, true); }
		if (Pick == 3) { HoldKey(EKeys::Down, true); }
		if (Pick == 4) { HoldKey(FMath::RandBool() ? EKeys::Left : EKeys::Right, true); }
	}
}
#endif
