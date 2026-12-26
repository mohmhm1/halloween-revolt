#pragma once

#include "CoreMinimal.h"
#include "CombatEnemy.h"
#include "RevoltSnow.h"
#include "RevoltEnemy.generated.h"

class UAnimSequence;
class USkeletalMesh;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UMaterialInterface;

/**
 *  Shared base for Christmas enemies. The template's mannequin still runs the fight, unseen,
 *  and a toy character from the art pack is shown in its place and plays matching moves.
 *  Each one is a child of BP_CombatEnemy, which the template's AI requires. */
UCLASS(abstract)
class ARevoltEnemy : public ACombatEnemy
{
	GENERATED_BODY()

public:

	ARevoltEnemy();

	/** Falling out of the level counts as a kill, so a wave can always finish */
	virtual void Tick(float DeltaSeconds) override;
	virtual void HandleDeath() override;
	virtual void ApplyDamage(float Damage, AActor* DamageCauser, const FVector& DamageLocation, const FVector& DamageImpulse) override;
	virtual void FellOutOfWorld(const class UDamageType& DamageType) override;

protected:

	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category="Revolt|Look") TObjectPtr<UStaticMeshComponent> Hat;
	UPROPERTY(VisibleAnywhere, Category="Revolt|Look") TObjectPtr<UStaticMeshComponent> HatBall;
	UPROPERTY(VisibleAnywhere, Category="Revolt|Look") TObjectPtr<UStaticMeshComponent> Head;

	UPROPERTY(EditAnywhere, Category="Revolt|Look") TObjectPtr<UMaterialInterface> SuitMaterial;
	UPROPERTY(EditAnywhere, Category="Revolt|Look") TObjectPtr<UMaterialInterface> HatMaterial;
	UPROPERTY(EditAnywhere, Category="Revolt|Look") TObjectPtr<UMaterialInterface> TrimMaterial;
	UPROPERTY(EditAnywhere, Category="Revolt|Look") TObjectPtr<UMaterialInterface> SkinMaterial;

	/** Bodies rigged to the mannequin's skeleton. Each enemy takes one at random and fights in it, with no puppet. */
	UPROPERTY(EditAnywhere, Category="Revolt|Look") TArray<TObjectPtr<USkeletalMesh>> Looks;
	UPROPERTY(EditAnywhere, Category="Revolt|Look") float SizeVariation = 0.07f;

	/** The character the player sees. Leave the mesh empty to show the plain mannequin. */
	UPROPERTY(VisibleAnywhere, Category="Revolt|Puppet") TObjectPtr<USkeletalMeshComponent> Puppet;
	UPROPERTY(VisibleAnywhere, Category="Revolt|Puppet") TObjectPtr<UStaticMeshComponent> PuppetWeapon;

	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") TObjectPtr<USkeletalMesh> PuppetMesh;
	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") TObjectPtr<UStaticMesh> WeaponMesh;
	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") FName WeaponBone;
	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") FTransform WeaponOffset;
	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") float PuppetScale = 0.73f;
	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") float PuppetYaw = -90.0f;
	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") TObjectPtr<UAnimSequence> IdleMove;
	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") TObjectPtr<UAnimSequence> WalkMove;
	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") TObjectPtr<UAnimSequence> RunMove;
	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") TObjectPtr<UAnimSequence> AttackMove;
	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") TObjectPtr<UAnimSequence> HurtMove;
	UPROPERTY(EditAnywhere, Category="Revolt|Puppet") TObjectPtr<UAnimSequence> DeathMove;

	void PlayMove(UAnimSequence* Move, bool bLoop, float Speed = 1.0f);

	UPROPERTY(Transient) TObjectPtr<UAnimSequence> CurrentMove;
	float HurtUntil = -1.0f;

	/** The template's AI ignores a player further off than this, so walk closer until it takes over */
	UPROPERTY(EditAnywhere, Category="Revolt", meta=(Units="cm")) float HuntBeyond = 2200.0f;
	void HuntFromAfar();
	float NextHuntCheck = 0.0f;

	void TickSounds();
	bool bWasAttacking = false;
	bool bLeftFootDown = false;
	FSnowFeet SnowFeet;
	float NextGiggle = 0.0f;
	/** Every elf keeps its own voice */
	float Voice = 1.0f;

	UPROPERTY(EditAnywhere, Category="Revolt") float EnemyScale = 1.0f;
};
