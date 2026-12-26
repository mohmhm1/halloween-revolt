#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RevoltSnow.generated.h"

class UStaticMeshComponent;
class UTexture2D;
class UTextureRenderTarget2D;
class UMaterialInstanceDynamic;

/** What a walker's two feet were doing a moment ago */
struct FSnowFeet
{
	FVector Was[2] = { FVector::ZeroVector, FVector::ZeroVector };
	bool bDown[2] = { true, true };
};

/** The falling snow, and the footprints in the snow on the ground. One of these serves the whole village.
 *  Flakes: M_Snowflake works out where each one is, so thousands cost the processor nothing. This only blows the wind.
 *  Footprints: each step is stamped into one big picture of the ground, T_Tracks, which M_SnowTerrain reads. Any number of steps costs the same. */
UCLASS()
class ARevoltSnow : public AActor
{
	GENERATED_BODY()

public:

	ARevoltSnow();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Presses a foot into the snow. Along points from heel to toe, Length is the boot's length in cm, Depth runs from 0 to 1. */
	static void Press(const UObject* From, const FVector& Foot, const FVector& Along, float Length, float Depth, bool bLeft);
	/** Call every frame for anyone who walks: leaves a print each time a foot comes to rest on the ground. Length is for a body of normal size. */
	static void Walk(const class ACharacter* Who, FSnowFeet& Feet, float Length, float Depth, float DeltaSeconds);
	/** The same for any body, such as an actor in the trailer. Floor is the height of the ground it walks on. */
	static void WalkBody(const class USkeletalMeshComponent* Body, FSnowFeet& Feet, float Size, float Floor, const FVector& Forward, float Length, float Depth, float DeltaSeconds);
	/** Heavier snow and harder wind, for the final fight */
	static void SetStorm(const UObject* From, bool bOn);

protected:

	struct FPress { FVector2D At; float Yaw, Length, Depth; bool bLeft; };

	static ARevoltSnow* Find(const UObject* From);

	UPROPERTY(VisibleAnywhere, Category="Snow") TObjectPtr<UStaticMeshComponent> Flakes;
	UPROPERTY() TObjectPtr<UTexture2D> Boot;
	UPROPERTY() TObjectPtr<UTextureRenderTarget2D> Tracks;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Sky;

	/** How many of the flakes fall: 1 is all of them */
	UPROPERTY(EditAnywhere, Category="Snow") float Calm = 0.55f;
	/** Wind in cm a second */
	UPROPERTY(EditAnywhere, Category="Snow") float Breeze = 45.0f;
	UPROPERTY(EditAnywhere, Category="Snow") float Gale = 190.0f;
	/** Seconds until falling snow has mostly filled a footprint */
	UPROPERTY(EditAnywhere, Category="Snow") float FillTime = 150.0f;
	/** The side of the square that T_Tracks covers, in cm. M_SnowTerrain uses the same number. */
	static constexpr float Covered = 5040.0f;

	TArray<FPress> Waiting;
	FVector Drift = FVector::ZeroVector;
	float Blow = 0.0f, Amount = 0.0f, NextFill = 0.0f;
	bool bStorm = false;
};
