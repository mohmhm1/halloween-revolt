#pragma once

#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "RevoltGrip.generated.h"

/** How the scythe is held at one moment. Places are in the chest's own directions (forward, right, up), in cm from the middle of the shoulders. */
struct FRevoltGrip
{
	/** The right hand, where the handle points (to the blade), and where the blade points from there */
	FVector Hand, Handle, Blade;
	/** Degrees the chest is turned to its left and bent forward, and how much of that replaces the clip's own */
	float Yaw, Lean, Own;
	/** Where on the handle each hand is, in cm from its middle, and whether the left one holds it at all */
	float Right, Left, LeftHolds;
};

UENUM()
enum class ERevoltMove : uint8 { None, Carry, Reaper, SlashLeft, SlashRight, Wheel, Rush, Split, FlingRight, FlingLeft };

/** A body whose head, arms and back can be turned on top of whatever clip it plays, and which can hold a scythe with both hands */
UCLASS()
class URevoltBody : public USkeletalMeshComponent
{
	GENERATED_BODY()

public:

	/** Bone name and the turn to add, in the body's own space: X is its left, Y its front, Z up */
	TArray<TPair<FName, FQuat>> Turns;
	/** Walking clips carry the body along. Held, it stays put, and the film sequence moves it. */
	bool bHoldRoot = false;

	/** Starts a swing from however the scythe is held now */
	void Swing(ERevoltMove NewMove);
	/** Moves the swing on. A finished or stopped one goes back to carrying. */
	void TickSwing(float DeltaSeconds);
	/** Shows one moment of a move, for the film */
	void ShowMove(ERevoltMove WhichMove, float At);
	void LetGo() { Move = ERevoltMove::None; }
	ERevoltMove GetMove() const { return Move; }
	/** A charged slash waits at the top until this is lifted */
	float HoldAt = -1.0f;

	/** What is in the hands. It must be attached to the hand_r bone. */
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Tool;

	virtual void FinalizeBoneTransform() override;

protected:

	void HoldTool(TArray<FTransform>& Bones, const FReferenceSkeleton& Tree);

	ERevoltMove Move = ERevoltMove::None;
	float MoveTime = 0.0f;
	FRevoltGrip Now, From;
	FTransform InHand;
	TArray<FTransform> Rest;
	TWeakObjectPtr<const USkeletalMesh> RestOf;
};
