#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RevoltBlood.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UDecalComponent;
class UMeshComponent;

/** All the blood in the game: flying drops, a short mist, stains on the snow, pools under bodies and spatter on whoever was near.
 *  One of these serves the whole village. Everything is reused, so a long fight costs no more than a short one. */
UCLASS()
class ARevoltBlood : public AActor
{
	GENERATED_BODY()

public:

	ARevoltBlood();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Blood bursting out at a point. Along is the way the blade was going, Amount 1 is a normal cut. */
	static void Splash(const UObject* From, const FVector& At, const FVector& Along, float Amount = 1.0f);
	/** A pool that spreads under a body once it has settled */
	static void Pool(const UObject* From, UMeshComponent* Body, FName Bone, float Size = 1.0f);
	/** Lays spatter over a body or a blade. Wet runs from 0, clean, to 1, drenched. */
	static void Stain(UMeshComponent* Body, float Wet, float Size = 2.5f);

	int32 CountStains() const;

protected:

	struct FDrop { FVector At, Speed; float Size, Floor, Born; };
	struct FPuff { FVector At, Speed; float Size, Born, Life, Roll; };
	struct FPooling { TWeakObjectPtr<UMeshComponent> Body; FName Bone; float Size, Due; };
	struct FSpreading { int32 Mark; float Size, Since; };

	static ARevoltBlood* Find(const UObject* From);
	void Burst(const FVector& At, const FVector& Along, float Amount);
	/** Paints one of the eight shapes on the ground below. Returns which mark it used, or -1. */
	int32 Paint(const FVector& Above, float Yaw, float Size, int32 Tile);
	bool GroundUnder(const FVector& At, FVector& Ground, FVector& Up) const;

	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Drops;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Mist;
	UPROPERTY() TObjectPtr<UMaterialInterface> StainMaterial;
	UPROPERTY() TObjectPtr<UMaterialInterface> SpatterMaterial;
	UPROPERTY(Transient) TArray<TObjectPtr<UDecalComponent>> Marks;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Inks;

	UPROPERTY(EditAnywhere, Category="Blood") int32 MostDrops = 360;
	UPROPERTY(EditAnywhere, Category="Blood") int32 MostPuffs = 36;
	/** Stains on the snow at once. The oldest makes way for the newest. */
	UPROPERTY(EditAnywhere, Category="Blood") int32 MostMarks = 90;

	TArray<FDrop> Flying;
	TArray<FPuff> Puffs;
	TArray<FPooling> Pooling;
	TArray<FSpreading> Spreading;
	int32 NextMark = 0;
	int32 DropsShown = 0, PuffsShown = 0;
};
