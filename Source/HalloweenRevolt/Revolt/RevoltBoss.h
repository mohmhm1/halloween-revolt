#pragma once

#include "CoreMinimal.h"
#include "RevoltEnemy.h"
#include "RevoltBoss.generated.h"

class UDecalComponent;
class UMaterialInstanceDynamic;

enum class EBossMove : uint8 { Arrive, Stalk, SwingUp, SlamUp, ChargeUp, Charge, Rest, Roar, Dead };

/**
 *  Santa, the last fight. He thinks for himself instead of using the template's AI.
 *  Every attack first paints red on the snow exactly where it will land, for long enough to walk out of it with the arrow keys alone. */
UCLASS()
class ARevoltBoss : public ARevoltEnemy
{
	GENERATED_BODY()

public:

	ARevoltBoss();

	virtual void Tick(float DeltaSeconds) override;
	virtual void ApplyDamage(float Damage, AActor* DamageCauser, const FVector& DamageLocation, const FVector& DamageImpulse) override;
	virtual float TakeDamage(float Damage, struct FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;
	virtual void HandleDeath() override;

	// The hits are timed here, so the template's animation events do nothing
	virtual void DoAttackTrace(FName DamageSourceBone) override {}
	virtual void CheckCombo() override {}
	virtual void CheckChargedAttack() override {}

	float GetHealthFraction() const { return FMath::Clamp(CurrentHP / MaxHP, 0.0f, 1.0f); }
	/** True if standing at At would be hit by the attack being wound up. Away is the quickest way out. */
	bool IsInDanger(const FVector& At, FVector& Away) const;
	FString Describe() const;

protected:

	virtual void BeginPlay() override;
	virtual void EndPlay(EEndPlayReason::Type Reason) override;

	void Enter(EBossMove NewMove, float Seconds);
	void ChooseAttack(float Distance);
	void WalkTo(const AActor& Hero);
	void TurnTo(const FVector& Direction, float DegreesPerSecond, float DeltaSeconds);
	void Act(UAnimSequence* Clip, float Speed, float From = 0.0f);
	/** Hurts the hero if they are within Radius of Centre */
	bool Strike(const FVector& Centre, float Radius, float Damage, float Push);
	void PaintMark(const FVector& Centre, float Along, float Across, bool bLane);
	void ClearMark();
	void TickBossSteps();
	FVector SwingCentre() const { return GetActorLocation() + GetActorForwardVector() * SwingAhead; }
	float Hurry() const { return bAngry ? 0.92f : 1.0f; }

	UPROPERTY(EditAnywhere, Category="Boss") TObjectPtr<UAnimSequence> SwingClip;
	UPROPERTY(EditAnywhere, Category="Boss") TObjectPtr<UAnimSequence> SlamClip;
	UPROPERTY(EditAnywhere, Category="Boss") TObjectPtr<class UMaterialInterface> MarkMaterial;
	UPROPERTY(VisibleAnywhere, Category="Boss") TObjectPtr<class UPointLightComponent> Rage;

	UPROPERTY(EditAnywhere, Category="Boss") float WalkSpeed = 300.0f;
	UPROPERTY(EditAnywhere, Category="Boss") float ChargeSpeed = 1250.0f;
	UPROPERTY(EditAnywhere, Category="Boss") float SwingAhead = 190.0f;
	UPROPERTY(EditAnywhere, Category="Boss") float SwingRadius = 220.0f;
	UPROPERTY(EditAnywhere, Category="Boss") float SwingWindUp = 1.25f;
	UPROPERTY(EditAnywhere, Category="Boss") float SwingDamage = 2.0f;
	UPROPERTY(EditAnywhere, Category="Boss") float SlamRadius = 450.0f;
	UPROPERTY(EditAnywhere, Category="Boss") float SlamWindUp = 1.75f;
	UPROPERTY(EditAnywhere, Category="Boss") float SlamDamage = 2.5f;
	UPROPERTY(EditAnywhere, Category="Boss") float ChargeWindUp = 1.1f;
	UPROPERTY(EditAnywhere, Category="Boss") float ChargeDamage = 2.5f;
	UPROPERTY(EditAnywhere, Category="Boss") float ChargeHalfWidth = 140.0f;
	UPROPERTY(EditAnywhere, Category="Boss") float ChargeLength = 1500.0f;
	/** Elves he calls when half his health is gone */
	UPROPERTY(EditAnywhere, Category="Boss") int32 Helpers = 3;

	UPROPERTY(Transient) TObjectPtr<UDecalComponent> Mark;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> MarkPaint;

	EBossMove Move = EBossMove::Arrive;
	EBossMove LastAttack = EBossMove::Stalk;
	int32 SameAttacks = 0;
	float MoveStart = 0.0f;
	float MoveEnd = 0.0f;
	float NextAttack = 0.0f;
	float NextCharge = 0.0f;
	float NextPath = 0.0f;

	/** The village tree, and how wide a circle he walks round it */
	FVector TreeAt = FVector::ZeroVector;
	bool bHasTree = false;
	float TreeRound = 570.0f;
	float LastProgress = 0.0f;
	float BestDistance = 0.0f;
	float LaneLength = 0.0f;
	FVector ChargeFrom = FVector::ZeroVector;
	FVector ChargeAlong = FVector::ForwardVector;
	bool bAngry = false;
	bool bChargeHit = false;
	bool bStepLeft = false;
};
