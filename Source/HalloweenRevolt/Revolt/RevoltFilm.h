#pragma once

#include "CoreMinimal.h"
#include "CineCameraActor.h"
#include "GameFramework/Actor.h"
#include "RevoltGrip.h"
#include "RevoltSnow.h"
#include "RevoltFilm.generated.h"

/** An actor for the trailer: the scarecrow, an elf or Santa, moved and posed by a film sequence. The game itself never uses it. */
UCLASS()
class ARevoltExtra : public AActor
{
	GENERATED_BODY()

public:

	ARevoltExtra();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual bool ShouldTickIfViewportsOnly() const override { return true; }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Film") TObjectPtr<URevoltBody> Body;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Film") TObjectPtr<class UStaticMeshComponent> Held;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Film") TObjectPtr<class UPointLightComponent> FaceGlow;

	/** Degrees. Nod is chin down, Turn is to its left, Tilt is onto its left shoulder. */
	UPROPERTY(EditAnywhere, Interp, Category="Film") float Nod = 0.0f;
	UPROPERTY(EditAnywhere, Interp, Category="Film") float Turn = 0.0f;
	UPROPERTY(EditAnywhere, Interp, Category="Film") float Tilt = 0.0f;
	/** Both arms lifted out to the sides, and the back bent forward */
	UPROPERTY(EditAnywhere, Interp, Category="Film") float ArmsOut = 0.0f;
	UPROPERTY(EditAnywhere, Interp, Category="Film") float Lean = 0.0f;
	/** One arm swung forward and up, from hanging at 0 to straight ahead at 90 */
	UPROPERTY(EditAnywhere, Interp, Category="Film") float RaiseLeft = 0.0f;
	UPROPERTY(EditAnywhere, Interp, Category="Film") float RaiseRight = 0.0f;
	UPROPERTY(EditAnywhere, Category="Film") bool bHoldRoot = true;
	/** The fire inside the pumpkin: 0 is out, 1 is as in the game */
	UPROPERTY(EditAnywhere, Interp, Category="Film") float Glow = 1.0f;
	/** How much of that fire falls on the face and coat. Full strength suits the game's distance, not a close shot. */
	UPROPERTY(EditAnywhere, Interp, Category="Film") float Spill = 0.3f;
	/** Blood on the body, and on what it holds */
	UPROPERTY(EditAnywhere, Interp, Category="Film") float Wet = 0.0f;
	UPROPERTY(EditAnywhere, Interp, Category="Film") float BladeWet = 0.0f;
	/** How it holds the scythe, if it has one, and how far into that move it is, in seconds */
	UPROPERTY(EditAnywhere, Category="Film") ERevoltMove Grip = ERevoltMove::Reaper;
	UPROPERTY(EditAnywhere, Interp, Category="Film") float GripTime = 0.0f;
	/** Not seen, but still leaves footprints */
	UPROPERTY(EditAnywhere, Interp, Category="Film") bool bGhost = false;
	UPROPERTY(EditAnywhere, Category="Film") bool bLeavesPrints = true;
	UPROPERTY(EditAnywhere, Category="Film") float BootLength = 34.0f;

protected:

	void Pose();
	UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> Paint;
	FSnowFeet Feet;
	FVector Was = FVector::ZeroVector;
	float ShownWet = 0.0f, ShownBlade = 0.0f;
};

/** The film camera: a sequence can pull its focus */
UCLASS()
class ARevoltLens : public ACineCameraActor
{
	GENERATED_BODY()

public:

	ARevoltLens(const FObjectInitializer& Init);
	virtual void Tick(float DeltaSeconds) override;

	/** Distance to what is sharp, in cm */
	UPROPERTY(EditAnywhere, Interp, Category="Film") float Focus = 300.0f;
};

/** Runs the set for the trailer: snow, storm, lamps and blood */
UCLASS()
class ARevoltFilmSet : public AActor
{
	GENERATED_BODY()

public:

	ARevoltFilmSet();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Brightness of every lamp and window: 1 is as in the game */
	UPROPERTY(EditAnywhere, Interp, Category="Film") float Lamps = 1.0f;
	/** Lamps and windows closer to this actor than this, in cm, have gone out */
	UPROPERTY(EditAnywhere, Interp, Category="Film") float Dark = 0.0f;
	/** 0 is steady light, 1 is about to fail */
	UPROPERTY(EditAnywhere, Interp, Category="Film") float Flicker = 0.0f;
	UPROPERTY(EditAnywhere, Interp, Category="Film") bool bStorm = false;
	/** Someone walked along these points before the shot began, a boot this long every Stride cm */
	UPROPERTY(EditAnywhere, Category="Film") TArray<FVector> Trail;
	UPROPERTY(EditAnywhere, Category="Film") float TrailBoot = 34.0f;
	UPROPERTY(EditAnywhere, Category="Film") float Stride = 74.0f;

protected:

	struct FLamp { TWeakObjectPtr<class ULightComponent> Light; float Full; FVector At; };
	struct FPane { TWeakObjectPtr<class UMaterialInstanceDynamic> Glass; float Full; FVector At; };
	TArray<FLamp> Lights;
	TArray<FPane> Panes;
	UPROPERTY(Transient) TArray<TObjectPtr<class UMaterialInstanceDynamic>> Kept;
};

/** Films real play for the trailer: -RevoltFilm=/path/to/pipe sends every finished frame, as raw BGRA dots, down a pipe that ffmpeg reads.
 *  Run with -benchmark -fps=N so that each frame is one step of time, however long it takes to draw. Tools/film_play.sh does all of it. */
UCLASS()
class ARevoltCapture : public AActor
{
	GENERATED_BODY()

public:

	ARevoltCapture() { PrimaryActorTick.bCanEverTick = true; }
	static bool IsFilming();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

protected:

	void Take(int32 Width, int32 Height, const TArray<FColor>& Dots);
	FDelegateHandle Hook;
	int File = -1;
	int32 Frames = 0;
	float From = 0.0f, Until = 1000.0f;
};
