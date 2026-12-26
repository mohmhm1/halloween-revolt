#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "RevoltHUD.generated.h"

/** Simple placeholder display: health, wave, elves left and messages. */
UCLASS()
class ARevoltHUD : public AHUD
{
	GENERATED_BODY()

public:

	ARevoltHUD();
	virtual void DrawHUD() override;

	/** The Esc menu line under the pointer: 0 resume, 1 start over, 2 quit, -1 none */
	int32 GetHovered() const { return Hovered; }
	/** The line lit up, by mouse or by arrow keys */
	int32 GetChosen() const { return Chosen; }
	void MoveChoice(int32 By) { Chosen = (Chosen + By + 3) % 3; }

	/** The template's AI prints its thoughts over each enemy. Keep them off the player's screen. */
	virtual void PostRender() override;

private:

	UPROPERTY() TObjectPtr<class UTexture2D> TitleArt;

	UPROPERTY() TObjectPtr<class UFont> Letters;

	/** Size is the letter height at 1080 lines. The font is drawn at its real size, so it stays sharp on any screen. */
	void Write(const FString& Text, float X, float Y, float Size, const FLinearColor& Colour, bool bCentred = false);
	void DrawMenu(const class ARevoltGameMode& Game);
	void DrawBoss(const class ARevoltGameMode& Game);
	/** The name of the combination just done, the run of hits, and the list of moves until each has been tried */
	void DrawCombos(const class ARevoltGameMode& Game, const class ARevoltHeroCharacter& Hero);
	/** The pale part of the boss's bar, which catches up slowly after each hit */
	float BossTrail = 0.0f;
	int32 Hovered = -1;
	int32 Chosen = 0;
	FVector2D LastMouse = FVector2D::ZeroVector;
};
