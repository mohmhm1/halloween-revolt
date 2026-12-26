#include "RevoltGameMode.h"

#include "HalloweenRevolt.h"
#include "RevoltBlood.h"
#include "RevoltSnow.h"
#include "RevoltFilm.h"
#include "RevoltBoss.h"
#include "RevoltEnemy.h"
#include "RevoltHeroCharacter.h"
#include "RevoltHUD.h"
#include "Algo/Sort.h"
#include "Components/AudioComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "EngineUtils.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "AudioMixerBlueprintLibrary.h"
#include "DynamicRHI.h"
#include "UnrealClient.h"
#include "Engine/Engine.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Scalability.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

ARevoltGameMode::ARevoltGameMode()
{
	HUDClass = ARevoltHUD::StaticClass();
	BossClass = ARevoltBoss::StaticClass();
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;
}

static const TCHAR* const PictureSettings[] = { TEXT("r.SecondaryScreenPercentage.GameViewport"), TEXT("r.ScreenPercentage") };

void ARevoltGameMode::ClearView()
{
	const APawn* Hero = UGameplayStatics::GetPlayerPawn(this, 0);
	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Tree || !Hero || !Camera) { return; }
	const FVector Trunk = Tree->GetActorLocation(), Eye = Camera->GetCameraLocation();
	auto InTheWay = [&](const AActor* Who, float Width) { return Who && FMath::PointDistToSegment(FVector(Trunk.X, Trunk.Y, 0), FVector(Eye.X, Eye.Y, 0), FVector(Who->GetActorLocation().X, Who->GetActorLocation().Y, 0)) < Width; };
	const float Now = GetWorld()->GetTimeSeconds();
	if (InTheWay(Hero, TreeWidth) || InTheWay(Boss, TreeWidth * 0.8f)) { TreeClearSince = Now; }
	// It comes back only once the view has stayed clear, so it doesn't flicker
	const bool bHide = Phase != ERevoltPhase::Title && Now - TreeClearSince < 0.4f;
	if (Tree->IsHidden() != bHide) { Tree->SetActorHiddenInGame(bHide); }
}

void ARevoltGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ClearView();

	// Real time, because hits briefly slow the game's own clock
	const double Now = FPlatformTime::Seconds();
	++PictureFrames;
	DrawTime += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
	if (!ARevoltCapture::IsFilming() && (PictureSince == 0.0 || Now - PictureSince >= 1.0)) { TunePicture(); }
#if !UE_BUILD_SHIPPING
	TickMenuTest();
	TickRecording();
#endif
}

void ARevoltGameMode::SetQuality()
{
	// The editor keeps its own settings
	if (GIsEditor || ARevoltCapture::IsFilming()) { return; }
	Scalability::FQualityLevels Levels = Scalability::GetQualityLevels();
	Levels.AntiAliasingQuality = Levels.GlobalIlluminationQuality = Levels.EffectsQuality = Levels.ReflectionQuality = Levels.ShadowQuality = 2;
	Levels.PostProcessQuality = 1;
	Scalability::SetQualityLevels(Levels);
	GEngine->SetMaxFPS(60.0f);
}

#if !UE_BUILD_SHIPPING
void ARevoltGameMode::TickRecording()
{
	float Length = 0.0f;
	if (RecordSince < 0.0 || !FParse::Value(FCommandLine::Get(), TEXT("RevoltRecord="), Length)) { return; }
	const double Now = FPlatformTime::Seconds();
	if (RecordSince == 0.0)
	{
		RecordSince = Now;
		UAudioMixerBlueprintLibrary::StartRecordingOutput(this, Length);
	}
	else if (Now - RecordSince > Length)
	{
		RecordSince = -1.0;
		UAudioMixerBlueprintLibrary::StopRecordingOutput(this, EAudioRecordingExportType::WavFile, TEXT("RevoltSound"), FString());
		UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT sound recorded"));
	}
}

void ARevoltGameMode::TickMenuTest()
{
	int32 Test = 0;
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!FParse::Value(FCommandLine::Get(), TEXT("RevoltMenu="), Test) || !PC) { return; }

	// Line: the menu line to point the mouse at first, -1 for none
	struct FStep { float At; FKey Key; int32 Line; };
	static const TArray<FStep> Tests[] = {
		{ { 2, EKeys::Escape, -1 }, { 4, EKeys::Escape, -1 }, { 5, EKeys::LeftMouseButton, -1 }, { 9, EKeys::Escape, -1 }, { 10, EKeys::Invalid, 0 }, { 10.5f, EKeys::LeftMouseButton, 0 },
			{ 12, EKeys::Escape, -1 }, { 13, EKeys::Invalid, 2 }, { 13.5f, EKeys::LeftMouseButton, 2 } },
		{ { 2, EKeys::Escape, -1 }, { 2.5f, EKeys::Down, -1 }, { 3, EKeys::Down, -1 }, { 3.5f, EKeys::SpaceBar, -1 } },
		{ { 2, EKeys::SpaceBar, -1 }, { 5, EKeys::LeftCommand, -1 }, { 5.2f, EKeys::Q, -1 } } };
	const TArray<FStep>& Steps = Tests[FMath::Clamp(Test, 1, 3) - 1];
	static const double Began = FPlatformTime::Seconds();
	const double Now = FPlatformTime::Seconds() - Began;
	if (MenuStep >= Steps.Num() || Now < Steps[MenuStep].At) { return; }

	const FStep& Step = Steps[MenuStep++];
	if (!Step.Key.IsValid() || MenuStep == 2) { FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("RevoltMenu_%d_%d"), Test, MenuStep), false, false); }
	if (Step.Line >= 0)
	{
		int32 X = 0, Y = 0;
		PC->GetViewportSize(X, Y);
		PC->SetMouseLocation(X / 2, (480 + 100 * Step.Line) * Y / 1080);
	}
	if (Step.Key.IsValid())
	{
		PC->InputKey(FInputKeyEventArgs::CreateSimulated(Step.Key, IE_Pressed, 1.0f));
		if (Step.Key != EKeys::LeftCommand) { PC->InputKey(FInputKeyEventArgs::CreateSimulated(Step.Key, IE_Released, 0.0f)); }
	}
	UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT menutest at=%.1f key=%s line=%d open=%d paused=%d phase=%d"), Now, *Step.Key.ToString(), Step.Line, bMenuOpen, GetWorld()->IsPaused(), (int32)Phase);
}
#endif

void ARevoltGameMode::TunePicture()
{
	const double Now = FPlatformTime::Seconds();
	const bool bFirst = PictureSince == 0.0;
	const float Milliseconds = DrawTime / FMath::Max(PictureFrames, 1);
	const float FramesPerSecond = bFirst ? 0.0f : PictureFrames / (Now - PictureSince);
	PictureSince = Now;
	DrawTime = 0.0;
	PictureFrames = 0;

	if (!bFirst && !bMenuOpen)
	{
		CalmSeconds = Milliseconds < SpareTime ? CalmSeconds + 1 : 0;
		if (Milliseconds > TightTime) { Detail -= Milliseconds > TightTime + 3.0f ? 5.0f : 2.0f; }
		else if (CalmSeconds >= 4) { Detail += 2.0f; CalmSeconds = 0; }
	}
	Detail = FMath::Clamp(Detail, LowestDetail, HighestDetail);
#if !UE_BUILD_SHIPPING
	// For measuring: hold the picture still
	FParse::Value(FCommandLine::Get(), TEXT("RevoltFinished="), Finished);
	FParse::Value(FCommandLine::Get(), TEXT("RevoltDetail="), Detail);
#endif

	const float Values[] = { Finished, Detail };
	for (int32 i = 0; i < 2; ++i)
	{
		if (IConsoleVariable* Setting = IConsoleManager::Get().FindConsoleVariable(PictureSettings[i])) { Setting->Set(Values[i], ECVF_SetByCode); }
	}
	if (PictureChecks++ % 5 == 0 && GetWorld()->GetGameViewport())
	{
		FVector2D Window;
		GetWorld()->GetGameViewport()->GetViewportSize(Window);
		UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT picture fps=%.0f draw=%.1fms window=%.0fx%.0f finished=%.0f%% detail=%.0f%%"), FramesPerSecond, Milliseconds, Window.X, Window.Y, Finished, Detail);
	}
}

/** Every recording is /Game/Art/Sound/<name>_<number>, so new takes only need importing */
void ARevoltGameMode::LoadSounds()
{
	static const TCHAR* const Names[] = { TEXT("step"), TEXT("elfstep"), TEXT("swing"), TEXT("heavy"), TEXT("slice"), TEXT("elfattack"), TEXT("elfhurt"), TEXT("elfdie"), TEXT("elfgiggle"),
		TEXT("herohurt"), TEXT("herodie"), TEXT("dodge"), TEXT("wave"), TEXT("clear"), TEXT("win"), TEXT("lose"), TEXT("select"), TEXT("wind"), TEXT("musictitle"), TEXT("musicfight"),
		TEXT("bossstep"), TEXT("bossattack"), TEXT("bosshurt"), TEXT("bossroar"), TEXT("bossdie"), TEXT("bosslaugh"), TEXT("slam"), TEXT("musicboss"), TEXT("spin"), TEXT("splat") };
	int32 Total = 0;
	for (const TCHAR* Name : Names)
	{
		FRevoltSounds& Set = Sounds.Add(Name);
		for (int32 i = 1; ; ++i)
		{
			const FString Asset = FString::Printf(TEXT("%s_%d"), Name, i);
			if (!FPackageName::DoesPackageExist(TEXT("/Game/Art/Sound/") + Asset)) { break; }
			if (USoundBase* Take = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Art/Sound/%s.%s"), *Asset, *Asset))) { Set.Takes.Add(Take); ++Total; }
		}
		if (Set.Takes.IsEmpty()) { UE_LOG(LogHalloweenRevolt, Warning, TEXT("REVOLT no sound called %s"), Name); }
	}
	UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT sounds loaded=%d"), Total);

	Fade = NewObject<USoundAttenuation>(this);
	Fade->Attenuation.AttenuationShapeExtents = FVector(500.0f, 0.0f, 0.0f);
	Fade->Attenuation.FalloffDistance = 3200.0f;
	Fade->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	Fade->Attenuation.bAttenuateWithLPF = true;
	Fade->Attenuation.LPFRadiusMin = 900.0f;
	Fade->Attenuation.LPFRadiusMax = 3500.0f;
}

USoundBase* ARevoltGameMode::PickSound(FName Name)
{
	FRevoltSounds* Set = Sounds.Find(Name);
	if (!Set || Set->Takes.IsEmpty()) { return nullptr; }
	// Never the same take twice running
	int32 Pick = FMath::RandHelper(Set->Takes.Num());
	if (Pick == Set->Last) { Pick = (Pick + 1) % Set->Takes.Num(); }
	Set->Last = Pick;
	return Set->Takes[Pick];
}

// Filming for the trailer has no sound, so every sound is written down with its picture number (the game clock slows on each hit) and laid under the pictures afterwards
static void NoteSound(const UObject* From, const USoundBase* Take, float Volume, float Tone, const FVector* At)
{
	if (!ARevoltCapture::IsFilming()) { return; }
	const APawn* Hero = UGameplayStatics::GetPlayerPawn(From, 0);
	const float Away = At && Hero ? FVector::Dist(*At, Hero->GetActorLocation()) : 0.0f;
	UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT heard %llu %s %.2f %.3f %.0f"), GFrameCounter, *Take->GetName(), Volume, Tone, Away);
}

void ARevoltGameMode::Sound(const UObject* From, FName Name, const FVector& At, float Volume, float Pitch)
{
	ARevoltGameMode* Mode = From->GetWorld()->GetAuthGameMode<ARevoltGameMode>();
	if (USoundBase* Take = Mode ? Mode->PickSound(Name) : nullptr)
	{
		const float Tone = Pitch * FMath::FRandRange(0.94f, 1.06f);
		UGameplayStatics::PlaySoundAtLocation(From, Take, At, Volume, Tone, 0.0f, Mode->Fade);
		NoteSound(From, Take, Volume, Tone, &At);
	}
}

void ARevoltGameMode::SoundFlat(const UObject* From, FName Name, float Volume)
{
	ARevoltGameMode* Mode = From->GetWorld()->GetAuthGameMode<ARevoltGameMode>();
	if (USoundBase* Take = Mode ? Mode->PickSound(Name) : nullptr) { UGameplayStatics::PlaySound2D(From, Take, Volume, 1.0f, 0.0f, nullptr, nullptr, true); NoteSound(From, Take, Volume, 1.0f, nullptr); }
}

void ARevoltGameMode::PlayMusic(FName Name, float Volume)
{
	if (Music) { Music->FadeOut(1.2f, 0.0f); }
	MusicVolume = Volume;
	USoundBase* Tune = PickSound(Name);
	Music = Tune ? UGameplayStatics::CreateSound2D(this, Tune, 1.0f, 1.0f, 0.0f, nullptr, false, false) : nullptr;
	if (Music)
	{
		Music->bIsUISound = true;
		Music->FadeIn(1.2f, Volume);
	}
}

void ARevoltGameMode::SetMenu(bool bOpen)
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC || bOpen == bMenuOpen) { return; }
	bMenuOpen = bOpen;
	UGameplayStatics::SetGamePaused(this, bOpen);
	PC->SetShowMouseCursor(bOpen);
	if (bOpen)
	{
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		PC->SetInputMode(Mode);
		int32 X = 0, Y = 0;
		PC->GetViewportSize(X, Y);
		PC->SetMouseLocation(X / 2, Y / 2);
	}
	else
	{
		PC->SetInputMode(FInputModeGameOnly());
	}
	if (Music) { Music->AdjustVolume(0.3f, bOpen ? MusicVolume * 0.4f : MusicVolume); }
	SoundFlat(this, TEXT("select"), 0.6f);
	UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT menu %s"), bOpen ? TEXT("open") : TEXT("closed"));
}

void ARevoltGameMode::ChooseMenu(int32 Item)
{
	switch (Item)
	{
	case 0:
		SetMenu(false);
		break;
	case 1:
		SetMenu(false);
		UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this)), true, TEXT("Again"));
		break;
	case 2:
		UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT quit chosen"));
		UKismetSystemLibrary::QuitGame(this, UGameplayStatics::GetPlayerController(this, 0), EQuitPreference::Quit, false);
		break;
	default:
		break;
	}
}

void ARevoltGameMode::EndPlay(const EEndPlayReason::Type Reason)
{
	// Playing inside the editor must not leave its own view blurry afterwards
	for (const TCHAR* Name : PictureSettings)
	{
		if (IConsoleVariable* Setting = IConsoleManager::Get().FindConsoleVariable(Name)) { Setting->Unset(ECVF_SetByCode); }
	}
	Super::EndPlay(Reason);
}

void ARevoltGameMode::BeginPlay()
{
	Super::BeginPlay();
	SetQuality();
	GetWorld()->SpawnActor<ARevoltBlood>();
	GetWorld()->SpawnActor<ARevoltSnow>();
#if !UE_BUILD_SHIPPING
	if (ARevoltCapture::IsFilming()) { GetWorld()->SpawnActor<ARevoltCapture>(); }
#endif
	LoadSounds();
	Wind = UGameplayStatics::CreateSound2D(this, PickSound(TEXT("wind")), 1.0f, 1.0f, 0.0f, nullptr, false, false);
	if (Wind) { Wind->FadeIn(2.0f, 0.5f); }
	PlayMusic(TEXT("musictitle"), 0.6f);

	// Small props shouldn't shove the camera into the hero's back
	TArray<AActor*> Small;
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("CameraIgnores"), Small);
	for (AActor* Prop : Small)
	{
		if (UPrimitiveComponent* Part = Cast<UPrimitiveComponent>(Prop->GetRootComponent()))
		{
			Part->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		}
	}

	TArray<AActor*> Trees;
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("VillageTree"), Trees);
	Tree = Trees.IsEmpty() ? nullptr : Trees[0];
	if (UPrimitiveComponent* Branches = Tree ? Cast<UPrimitiveComponent>(Tree->GetRootComponent()) : nullptr) { Branches->SetCastHiddenShadow(true); }

	TArray<AActor*> Found;
	UGameplayStatics::GetAllActorsWithTag(this, SpawnTag, Found);
	SpawnPoints.Append(Found);
	if (SpawnPoints.IsEmpty() || !ElfClass)
	{
		UE_LOG(LogHalloweenRevolt, Error, TEXT("REVOLT cannot start: %d spawn points, elf class %s"), SpawnPoints.Num(), *GetNameSafe(ElfClass));
		return;
	}
	// The title shows once. Playing again goes straight back into the fight.
	if (UGameplayStatics::HasOption(OptionsString, TEXT("Again")) || FParse::Param(FCommandLine::Get(), TEXT("RevoltBot")))
	{
		RequestStart();
	}
}

bool ARevoltGameMode::RequestStart()
{
	if (Phase != ERevoltPhase::Title || SpawnPoints.IsEmpty())
	{
		return false;
	}
	Phase = ERevoltPhase::Intro;
	SoundFlat(this, TEXT("wave"), 0.8f);
	// Losing to the boss brings you back to the boss, not to the first wave
	if (UGameplayStatics::HasOption(OptionsString, TEXT("Boss")) || FParse::Param(FCommandLine::Get(), TEXT("RevoltBoss")))
	{
		Wave = WaveSizes.Num();
		AnnounceBoss();
		return true;
	}
	PlayMusic(TEXT("musicfight"), 0.5f);
	GetWorldTimerManager().SetTimer(PhaseTimer, this, &ARevoltGameMode::StartNextWave, IntroTime);
	return true;
}

void ARevoltGameMode::SetPhase(ERevoltPhase NewPhase)
{
	Phase = NewPhase;
	PhaseSince = GetWorld()->GetTimeSeconds();
	const ARevoltHeroCharacter* Hero = Cast<ARevoltHeroCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	UE_LOG(LogHalloweenRevolt, Display, TEXT("REVOLT phase=%s wave=%d kills=%d health=%.2f time=%.1f"),
		*UEnum::GetValueAsString(Phase), Wave, Kills, Hero ? Hero->GetHealthFraction() : 0.0f, GetWorld()->GetTimeSeconds());
	switch (Phase)
	{
	case ERevoltPhase::Fighting: if (Wave > 1) { SoundFlat(this, TEXT("wave"), 0.8f); } break;
	case ERevoltPhase::BossComing: PlayMusic(NAME_None, 0.0f); SoundFlat(this, TEXT("wave"), 0.9f); break;
	case ERevoltPhase::Boss: PlayMusic(TEXT("musicboss"), 0.55f); break;
	case ERevoltPhase::Breather: SoundFlat(this, TEXT("clear"), 0.7f); break;
	case ERevoltPhase::Won: PlayMusic(TEXT("musictitle"), 0.4f); SoundFlat(this, TEXT("win"), 0.8f); break;
	case ERevoltPhase::Lost: PlayMusic(TEXT("musictitle"), 0.4f); SoundFlat(this, TEXT("lose"), 0.8f); break;
	default: break;
	}
}

void ARevoltGameMode::StartNextWave()
{
	if (Phase == ERevoltPhase::Lost || !WaveSizes.IsValidIndex(Wave)) { return; }

	ToSpawn = WaveSizes[Wave++];
	SetPhase(ERevoltPhase::Fighting);
	GetWorldTimerManager().SetTimer(SpawnTimer, this, &ARevoltGameMode::SpawnElf, SpawnInterval, true, 0.0f);
}

void ARevoltGameMode::SpawnElf()
{
	if (ToSpawn <= 0)
	{
		GetWorldTimerManager().ClearTimer(SpawnTimer);
		return;
	}
	if (Alive >= MaxAlive) { return; }

	const AActor* Point = SpawnPoints[NextSpawnPoint++ % SpawnPoints.Num()];
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
	const FTransform Where(Point->GetActorRotation(), Point->GetActorLocation() + FVector(0, 0, 95));
	if (ARevoltEnemy* Elf = GetWorld()->SpawnActor<ARevoltEnemy>(ElfClass, Where, Params))
	{
		Elf->OnEnemyDied.AddDynamic(this, &ARevoltGameMode::ElfDied);
		--ToSpawn;
		++Alive;
	}
}

void ARevoltGameMode::ElfDied()
{
	--Alive;
	++Kills;
	if (Phase == ERevoltPhase::Boss)
	{
		if (ARevoltHeroCharacter* Hero = Cast<ARevoltHeroCharacter>(UGameplayStatics::GetPlayerPawn(this, 0))) { Hero->Heal(HelperHeal); }
	}
	if (ToSpawn > 0 || Alive > 0 || Phase != ERevoltPhase::Fighting) { return; }

	if (Wave >= WaveSizes.Num())
	{
		AnnounceBoss();
		return;
	}
	SetPhase(ERevoltPhase::Breather);
	if (ARevoltHeroCharacter* Hero = Cast<ARevoltHeroCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
	{
		Hero->Heal(BreatherHeal);
	}
	GetWorldTimerManager().SetTimer(PhaseTimer, this, &ARevoltGameMode::StartNextWave, BreatherTime);
}

void ARevoltGameMode::AnnounceBoss()
{
	SetPhase(ERevoltPhase::BossComing);
	if (ARevoltHeroCharacter* Hero = Cast<ARevoltHeroCharacter>(UGameplayStatics::GetPlayerPawn(this, 0))) { Hero->Heal(1.0f); }
	Storm();
	GetWorldTimerManager().SetTimer(PhaseTimer, this, &ARevoltGameMode::SpawnBoss, BossWait);
}

/** Thicker fog, more snow and a hard wind */
void ARevoltGameMode::Storm()
{
	TArray<AActor*> Found;
	UGameplayStatics::GetAllActorsOfClass(this, AExponentialHeightFog::StaticClass(), Found);
	for (AActor* Fog : Found)
	{
		UExponentialHeightFogComponent* Air = Cast<AExponentialHeightFog>(Fog)->GetComponent();
		Air->SetFogDensity(Air->FogDensity * 1.6f);
	}
	ARevoltSnow::SetStorm(this, true);
}

void ARevoltGameMode::SpawnBoss()
{
	const APawn* Hero = UGameplayStatics::GetPlayerPawn(this, 0);
	if (Phase != ERevoltPhase::BossComing || !Hero) { return; }

	// He comes from the edge of the village that the player is looking at
	const FVector View = Hero->GetControlRotation().Vector().GetSafeNormal2D();
	TArray<AActor*> Order(SpawnPoints);
	Algo::SortBy(Order, [&](const AActor* Point)
	{
		const FVector To = Point->GetActorLocation() - Hero->GetActorLocation();
		return FVector::DotProduct(To.GetSafeNormal2D(), View) + (To.Size2D() < 900.0f ? -2.0f : 0.0f);
	}, TGreater<>());
	const FVector Up(0, 0, 200);
	FActorSpawnParameters Params;
	for (const AActor* Point : Order)
	{
		Params.SpawnCollisionHandlingOverride = Point == Order.Last() ? ESpawnActorCollisionHandlingMethod::AlwaysSpawn : ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
		const FRotator Facing(0.0f, (Hero->GetActorLocation() - Point->GetActorLocation()).Rotation().Yaw, 0.0f);
		Boss = GetWorld()->SpawnActor<ARevoltBoss>(BossClass, FTransform(Facing, Point->GetActorLocation() + Up), Params);
		if (Boss) { break; }
	}
	if (!Boss) { UE_LOG(LogHalloweenRevolt, Error, TEXT("REVOLT the boss could not be placed")); SetPhase(ERevoltPhase::Won); return; }
	Boss->OnEnemyDied.AddDynamic(this, &ARevoltGameMode::BossDied);
	SetPhase(ERevoltPhase::Boss);
}

void ARevoltGameMode::CallHelpers(int32 Count)
{
	ToSpawn += Count;
	GetWorldTimerManager().SetTimer(SpawnTimer, this, &ARevoltGameMode::SpawnElf, SpawnInterval, true, 0.0f);
}

void ARevoltGameMode::BossDied()
{
	if (Phase != ERevoltPhase::Boss) { return; }
	++Kills;
	ToSpawn = 0;
	GetWorldTimerManager().ClearTimer(SpawnTimer);
	SetPhase(ERevoltPhase::Won);
	// The village falls with him
	TArray<ARevoltEnemy*> Rest;
	for (TActorIterator<ARevoltEnemy> It(GetWorld()); It; ++It) { if (*It != Boss && It->CurrentHP > 0.0f) { Rest.Add(*It); } }
	for (ARevoltEnemy* Elf : Rest) { Elf->ApplyDamage(1000.0f, Boss, Elf->GetActorLocation(), FVector(0, 0, 250)); }
}

void ARevoltGameMode::HeroDied()
{
	if (Phase == ERevoltPhase::Won) { return; }
	SetPhase(ERevoltPhase::Lost);
	GetWorldTimerManager().ClearTimer(SpawnTimer);
	GetWorldTimerManager().ClearTimer(PhaseTimer);
}

void ARevoltGameMode::RequestRestart()
{
	if (IsOver())
	{
		const bool bBossAgain = Phase == ERevoltPhase::Lost && Boss;
		UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this)), true, bBossAgain ? TEXT("Again?Boss") : TEXT("Again"));
	}
}
