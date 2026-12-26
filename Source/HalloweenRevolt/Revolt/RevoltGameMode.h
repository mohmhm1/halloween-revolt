#pragma once

#include "CoreMinimal.h"
#include "CombatGameMode.h"
#include "RevoltGameMode.generated.h"

class ARevoltEnemy;
class ARevoltBoss;

UENUM()
enum class ERevoltPhase : uint8 { Title, Intro, Fighting, Breather, Won, Lost, BossComing, Boss };

/** Sends waves of elves and decides when the village has fallen. */
class USoundBase;

USTRUCT()
struct FRevoltSounds
{
	GENERATED_BODY()
	UPROPERTY() TArray<TObjectPtr<USoundBase>> Takes;
	int32 Last = -1;
};

UCLASS(abstract)
class ARevoltGameMode : public ACombatGameMode
{
	GENERATED_BODY()

public:

	ARevoltGameMode();

	void HeroDied();
	void RequestRestart();

	/** Leaves the title screen. Returns true if that is what the button press was for. */
	bool RequestStart();

	/** Plays one of the recordings called Name, at a place in the village or, with no place, straight to the speakers */
	static void Sound(const UObject* From, FName Name, const FVector& At, float Volume = 1.0f, float Pitch = 1.0f);
	static void SoundFlat(const UObject* From, FName Name, float Volume = 1.0f);

	/** Esc menu */
	void SetMenu(bool bOpen);
	void ChooseMenu(int32 Item);
	bool IsMenuOpen() const { return bMenuOpen; }

	ERevoltPhase GetPhase() const { return Phase; }
	bool IsOver() const { return Phase == ERevoltPhase::Won || Phase == ERevoltPhase::Lost; }
	float SecondsInPhase() const { return GetWorld()->GetTimeSeconds() - PhaseSince; }
	int32 GetWave() const { return Wave; }
	int32 GetWaveCount() const { return WaveSizes.Num(); }
	int32 GetElvesLeft() const { return ToSpawn + Alive; }
	int32 GetKills() const { return Kills; }
	const ARevoltBoss* GetBoss() const { return Boss; }
	/** Elves that join the boss */
	void CallHelpers(int32 Count);

protected:

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaSeconds) override;

	/** Hides the village tree, but not its shadow, while it stands between the camera and the hero or the boss */
	void ClearView();
	UPROPERTY(Transient) TObjectPtr<AActor> Tree;
	float TreeClearSince = 0.0f;
	UPROPERTY(EditAnywhere, Category="Revolt|Picture", meta=(Units="cm")) float TreeWidth = 425.0f;

	/** Holds a steady 60 frames a second: trades a little sharpness only when the graphics chip falls behind */
	void TunePicture();

	/** Size of the finished picture, as a share of the screen's own dots */
	UPROPERTY(EditAnywhere, Category="Revolt|Picture") float Finished = 67.0f;
	/** How much of that is drawn fresh each frame. The rest is rebuilt from earlier frames. */
	UPROPERTY(EditAnywhere, Category="Revolt|Picture") float LowestDetail = 47.0f;
	UPROPERTY(EditAnywhere, Category="Revolt|Picture") float HighestDetail = 75.0f;
	UPROPERTY(EditAnywhere, Category="Revolt|Picture") float Detail = 58.0f;
	/** Milliseconds of drawing per frame to aim between. 60 frames a second allows 16.6. */
	UPROPERTY(EditAnywhere, Category="Revolt|Picture") float SpareTime = 13.0f;
	UPROPERTY(EditAnywhere, Category="Revolt|Picture") float TightTime = 15.3f;
	double PictureSince = 0.0;
	double DrawTime = 0.0;
	int32 PictureFrames = 0;
	int32 PictureChecks = 0;
	/** Seconds in a row with time to spare. Detail only goes back up after a calm stretch, so the picture doesn't keep shifting. */
	int32 CalmSeconds = 0;
	/** Picks quality levels a laptop can draw 60 times a second at full screen size */
	void SetQuality();
#if !UE_BUILD_SHIPPING
	/** -RevoltMenu=1..4: presses the real menu keys and reports, for Tools/menu_test.sh */
	void TickMenuTest();
	int32 MenuStep = 0;
	/** -RevoltRecord=seconds: saves what the speakers get to Saved/BouncedWavFiles, to check the sound */
	void TickRecording();
	double RecordSince = 0.0;
#endif

	UPROPERTY(Transient) TMap<FName, FRevoltSounds> Sounds;
	UPROPERTY(Transient) TObjectPtr<class USoundAttenuation> Fade;
	UPROPERTY(Transient) TObjectPtr<class UAudioComponent> Music;
	UPROPERTY(Transient) TObjectPtr<class UAudioComponent> Wind;
	USoundBase* PickSound(FName Name);
	void LoadSounds();
	void PlayMusic(FName Name, float Volume);
	float MusicVolume = 0.0f;

	void StartNextWave();
	void SpawnElf();
	void AnnounceBoss();
	void SpawnBoss();
	void Storm();

	UFUNCTION()
	void BossDied();

	UFUNCTION()
	void ElfDied();

	void SetPhase(ERevoltPhase NewPhase);

	UPROPERTY(EditAnywhere, Category="Revolt") TSubclassOf<ARevoltEnemy> ElfClass;

	UPROPERTY(EditAnywhere, Category="Revolt") TSubclassOf<ARevoltBoss> BossClass;
	/** Quiet before the boss walks in */
	UPROPERTY(EditAnywhere, Category="Revolt", meta=(Units="s")) float BossWait = 5.0f;
	UPROPERTY(Transient) TObjectPtr<ARevoltBoss> Boss;

	/** Elves in each wave */
	UPROPERTY(EditAnywhere, Category="Revolt") TArray<int32> WaveSizes = { 5, 10, 16 };

	/** Health given back after each wave, as a share of the full bar */
	UPROPERTY(EditAnywhere, Category="Revolt") float BreatherHeal = 0.3f;

	/** Health given back for each elf the boss called that you cut down */
	UPROPERTY(EditAnywhere, Category="Revolt") float HelperHeal = 0.1f;

	/** Most elves fighting at once */
	UPROPERTY(EditAnywhere, Category="Revolt") int32 MaxAlive = 8;

	UPROPERTY(EditAnywhere, Category="Revolt", meta=(Units="s")) float IntroTime = 4.0f;
	UPROPERTY(EditAnywhere, Category="Revolt", meta=(Units="s")) float BreatherTime = 5.0f;
	UPROPERTY(EditAnywhere, Category="Revolt", meta=(Units="s")) float SpawnInterval = 0.35f;

	/** Actors with this tag mark where elves come from */
	UPROPERTY(EditAnywhere, Category="Revolt") FName SpawnTag = TEXT("ElfSpawn");

	UPROPERTY(Transient) TArray<TObjectPtr<AActor>> SpawnPoints;

	bool bMenuOpen = false;
	ERevoltPhase Phase = ERevoltPhase::Title;
	float PhaseSince = 0.0f;
	int32 Wave = 0;
	int32 ToSpawn = 0;
	int32 Alive = 0;
	int32 Kills = 0;
	int32 NextSpawnPoint = 0;
	FTimerHandle PhaseTimer;
	FTimerHandle SpawnTimer;
};
