#pragma once

#include "CoreMinimal.h"
#include "CombatCharacter.h"
#include "RevoltSnow.h"
#include "RevoltHeroCharacter.generated.h"

class UStaticMeshComponent;
class UMaterialInterface;
class UInputAction;
class UInputMappingContext;
class ARevoltEnemy;

/** What the third slash turns into. The arrow held at that moment decides. */
enum class ECombo : uint8 { None, Wheel, Rush, Split, Fling };

/** The player: a pumpkin-headed scarecrow with a scythe. */
UCLASS(abstract)
class ARevoltHeroCharacter : public ACombatCharacter
{
	GENERATED_BODY()

public:

	ARevoltHeroCharacter(const FObjectInitializer& Init);

	virtual void DoMove(float Right, float Forward) override;
	virtual void DoLook(float Yaw, float Pitch) override;
	virtual void DoComboAttackStart() override;
	virtual void DoChargedAttackStart() override;
	virtual void DoAttackTrace(FName DamageSourceBone) override;
	virtual void CheckCombo() override;
	virtual void HandleDeath() override;
	virtual void FellOutOfWorld(const class UDamageType& DamageType) override;
	virtual float TakeDamage(float Damage, struct FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;
	virtual void Tick(float DeltaSeconds) override;

	/** Quick burst of movement that ignores damage */
	UFUNCTION(BlueprintCallable, Category="Revolt")
	void Dodge();

	float GetHealthFraction() const { return MaxHP > 0.0f ? FMath::Clamp(CurrentHP / MaxHP, 0.0f, 1.0f) : 0.0f; }
	bool IsAlive() const { return CurrentHP > 0.0f; }

	/** Rattles the camera. 1 is a solid hit nearby. */
	void Shake(float Strength) { ShakeNow = FMath::Max(ShakeNow, Strength); }

	/** For the screen: the last combination, how long ago it was, which ones have been done, and the run of hits */
	static const TCHAR* ComboName(ECombo Which);
	ECombo GetLastCombo() const { return LastCombo; }
	float SinceCombo() const { return GetWorld()->GetTimeSeconds() - ComboStart; }
	bool HasDone(ECombo Which) const { return (CombosDone & (1 << (int32)Which)) != 0; }
	/** True once two slashes are in and the next one will be a combination */
	bool IsComboReady() const;
	int32 GetHitRun() const { return HitRun; }
	float SinceHit() const { return GetWorld()->GetTimeSeconds() - LastHitTime; }

	/** Gives back a share of full health, from 0 to 1 */
	void Heal(float Share);

protected:

	virtual void BeginPlay() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	/** Turns the hero toward the closest elf in range so swings connect */
	void FaceNearestEnemy();

	/** One sweep of the blade. Returns how many it caught. Skip holds those this move has already cut. */
	struct FCut { float Reach = 0.0f, HalfAngle = 60.0f, Damage = 1.0f, Push = 420.0f, Lift = 220.0f, Ahead = 0.0f, Blood = 1.0f, Pitch = 1.0f; };
	int32 Cut(const FCut& How, TSet<AActor*>* Skip = nullptr);
	/** Starts the next slash, or the combination, as soon as the last one lets go */
	void TrySwing();
	ECombo PickCombo() const;
	void StartCombo(ECombo NewCombo);
	void TickCombo(float DeltaSeconds);
	void EndCombo();
	bool IsMidSwing() const;
	void Freeze(float Seconds);
	void ShowTrail(float Head, float Fade);
	void RestartPressed();
	void SlashPressed();
	void SlashHeld();
	/** Swings the camera round behind the hero, so the arrow keys are all you need to steer */
	void SteerCamera(float DeltaSeconds);
	const ARevoltEnemy* PickThreat();
	void MenuPressed();
	void MenuClicked();
	void MenuUp() { MenuMove(-1); }
	void MenuDown() { MenuMove(1); }
	void MenuEnter();
	void MenuMove(int32 By);
	void ChooseMenuLine(int32 Line);
	void QuitPressed();
	void TickSteps();
	/** True if the press only started the game */
	bool LeftTitle() const;
	void LevelCamera();
	void EndHitStop();
	/** The body, which holds the scythe in both hands */
	class URevoltBody* Holder() const;

	UPROPERTY(VisibleAnywhere, Category="Revolt|Look")
	TObjectPtr<UStaticMeshComponent> PumpkinHead;

	UPROPERTY(VisibleAnywhere, Category="Revolt|Look")
	TArray<TObjectPtr<UStaticMeshComponent>> GlowParts;

	UPROPERTY(VisibleAnywhere, Category="Revolt|Look")
	TArray<TObjectPtr<UStaticMeshComponent>> WoodParts;

	UPROPERTY(VisibleAnywhere, Category="Revolt|Look")
	TArray<TObjectPtr<UStaticMeshComponent>> BladeParts;

	UPROPERTY(VisibleAnywhere, Category="Revolt|Look")
	TObjectPtr<UStaticMeshComponent> Scythe;

	UPROPERTY(VisibleAnywhere, Category="Revolt|Look")
	TObjectPtr<class UPointLightComponent> FaceGlow;

	/** Moonlight on the hero's back, for the hero alone, so a dark coat doesn't vanish against Santa or the houses */
	UPROPERTY(VisibleAnywhere, Category="Revolt")
	TObjectPtr<class UPointLightComponent> BackLight;

	UPROPERTY(EditAnywhere, Category="Revolt|Look") TObjectPtr<class UStaticMesh> ScytheMesh;
	UPROPERTY(EditAnywhere, Category="Revolt|Look") FTransform ScytheOffset;

	/** Placeholder looks. A part with no material here is not shown. */
	UPROPERTY(EditAnywhere, Category="Revolt|Look") TObjectPtr<UMaterialInterface> BodyMaterial;
	UPROPERTY(EditAnywhere, Category="Revolt|Look") TObjectPtr<UMaterialInterface> PumpkinMaterial;
	UPROPERTY(EditAnywhere, Category="Revolt|Look") TObjectPtr<UMaterialInterface> GlowMaterial;
	UPROPERTY(EditAnywhere, Category="Revolt|Look") TObjectPtr<UMaterialInterface> WoodMaterial;
	UPROPERTY(EditAnywhere, Category="Revolt|Look") TObjectPtr<UMaterialInterface> BladeMaterial;

	/** How far in front of the hero the scythe reaches */
	UPROPERTY(EditAnywhere, Category="Revolt|Scythe", meta=(Units="cm")) float ScytheReach = 215.0f;

	/** Half-width of the scythe's sweep, in degrees */
	UPROPERTY(EditAnywhere, Category="Revolt|Scythe") float ScytheHalfAngle = 60.0f;

	UPROPERTY(EditAnywhere, Category="Revolt|Scythe") float ChargedDamageMultiplier = 3.0f;
	UPROPERTY(EditAnywhere, Category="Revolt|Scythe", meta=(Units="s")) float HitStopSeconds = 0.06f;
	UPROPERTY(EditAnywhere, Category="Revolt|Scythe", meta=(Units="cm")) float AimAssistRange = 450.0f;

	UPROPERTY(EditAnywhere, Category="Revolt|Dodge") float DodgeSpeed = 1300.0f;
	UPROPERTY(EditAnywhere, Category="Revolt|Dodge", meta=(Units="s")) float DodgeCooldown = 0.8f;
	UPROPERTY(EditAnywhere, Category="Revolt|Dodge", meta=(Units="s")) float DodgeSafeTime = 0.35f;

	/** Safety window after each hit, so a crowd can't take all your health at once */
	UPROPERTY(EditAnywhere, Category="Revolt|Dodge", meta=(Units="s")) float HurtSafeTime = 0.35f;

	/** How fast the left and right arrows turn the view, in degrees a second */
	UPROPERTY(EditAnywhere, Category="Revolt|Camera") float SteerSpeed = 75.0f;
	/** Fastest the view turns by itself to show the closest elf while no arrow is held */
	UPROPERTY(EditAnywhere, Category="Revolt|Camera") float FindElfSpeed = 150.0f;
	/** An elf this close to the middle of the view, in degrees, needs no turning */
	UPROPERTY(EditAnywhere, Category="Revolt|Camera") float FindElfSlack = 18.0f;
	UPROPERTY(EditAnywhere, Category="Revolt|Camera") float ViewPitch = -15.0f;
	/** Holding the slash key swings again this often */
	UPROPERTY(EditAnywhere, Category="Revolt|Scythe", meta=(Units="s")) float HoldSlashEvery = 0.2f;

	/** How long after a slash begins the next one still counts as part of the run */
	UPROPERTY(EditAnywhere, Category="Revolt|Combos", meta=(Units="s")) float ChainWindow = 1.9f;
	UPROPERTY(EditAnywhere, Category="Revolt|Combos", meta=(Units="cm")) float RushLength = 680.0f;
	UPROPERTY() TObjectPtr<class UAnimSequence> WheelClip;
	UPROPERTY() TObjectPtr<class UAnimSequence> RushClip;
	UPROPERTY() TObjectPtr<class UAnimSequence> SplitClip;
	UPROPERTY() TObjectPtr<class UAnimSequence> FlingClip;
	/** The glowing sweep behind a combination */
	UPROPERTY(VisibleAnywhere, Category="Revolt|Combos") TObjectPtr<UStaticMeshComponent> Trail;
	UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> TrailPaint;

	/** Slashes begun in this run, up to two. The third press is a combination. */
	int32 Chain = 0;
	/** Presses of Space not used yet */
	int32 Waiting = 0;
	float PressTime = -100.0f;
	float HeldTime = -100.0f;
	FVector2D PressSteer = FVector2D::ZeroVector;
	float SwingStart = -100.0f;
	/** The blade has landed, so the next slash may cut the rest of this one short */
	bool bSwingOpen = false;

	ECombo Combo = ECombo::None;
	ECombo LastCombo = ECombo::None;
	float ComboStart = -100.0f;
	int32 ComboCuts = 0;
	float ComboSide = 1.0f;
	FVector ComboWay = FVector::ForwardVector;
	TSet<AActor*> ComboHits;
	TArray<TWeakObjectPtr<AActor>> PassedThrough;
	int32 CombosDone = 0;
	int32 HitRun = 0;
	float LastHitTime = -100.0f;
	float Wet = 0.0f;

	/** Moves the camera back while the boss is up, so he fits on screen */
	void TickCamera(float DeltaSeconds);
	UPROPERTY(EditAnywhere, Category="Revolt|Camera", meta=(Units="cm")) float BossCameraDistance = 640.0f;
	float ShakeNow = 0.0f;
	TOptional<FRotator> RestingCamera;

	FVector2D Steer = FVector2D::ZeroVector;
	float LastSteerTime = -100.0f;
	float LastLookTime = -100.0f;
	float LastSlashTime = -100.0f;
	float LastCutTime = -100.0f;
	/** When an arrow was last pressed afresh, or swapped for another */
	float SteerBegan = -100.0f;
	float TurnNow = 0.0f;
	TWeakObjectPtr<const ARevoltEnemy> Threat;

	UPROPERTY(Transient) TObjectPtr<UInputAction> SlashAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> DodgeAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> RestartAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> MenuAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> MenuClickAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> QuitAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> MenuUpAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> MenuDownAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> MenuEnterAction;
	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> RevoltMappings;
	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> MenuMappings;
	bool bLeftFootDown = false;
	FSnowFeet SnowFeet;
	void MapMenuClicks(bool bOn);

	float LastDodgeTime = -100.0f;
	float SafeUntilTime = -100.0f;
	FTimerHandle HitStopTimer;

#if !UE_BUILD_SHIPPING
	/** Self-playing test mode, on only with -RevoltBot */
	void TickBot(float DeltaSeconds);
	void TickKeys();
	/** Holds or lets go of a real key */
	void HoldKey(const FKey& Key, bool bDown);
	TSet<FKey> HeldKeys;
	int32 KeyStep = 0;
	bool bBot = false;
	float BotNextDecision = 0.0f;
	float BotNextReport = 0.0f;
	float BotNextPhoto = 1.0f;
	int32 BotSwings = 0;
	int32 BotHits = 0;
#endif
};
