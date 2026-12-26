#include "RevoltHUD.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

#include "RevoltBoss.h"
#include "RevoltGameMode.h"
#include "RevoltHeroCharacter.h"
#include "Engine/Canvas.h"
#include "CanvasItem.h"
#include "Fonts/SlateFontInfo.h"
#include "GameFramework/PlayerController.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "UObject/ConstructorHelpers.h"

ARevoltHUD::ARevoltHUD()
{
	static ConstructorHelpers::FObjectFinder<UTexture2D> Art(TEXT("/Game/Art/Generated/title_screen.title_screen"));
	TitleArt = Art.Object;
	static ConstructorHelpers::FObjectFinder<UFont> Roboto(TEXT("/Engine/EngineFonts/Roboto.Roboto"));
	Letters = Roboto.Object;
}

void ARevoltHUD::Write(const FString& Text, float X, float Y, float Size, const FLinearColor& Colour, bool bCentred)
{
	const float S = Canvas->SizeY / 1080.0f;
	FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(Text), FSlateFontInfo(Letters.Get(), Size * S, TEXT("Bold")), Colour);
	Item.bCentreX = bCentred;
	Item.EnableShadow(FLinearColor(0, 0, 0, 0.8f), FVector2D(FMath::Max(1.0f, Size * 0.05f * S)));
	Canvas->DrawItem(Item);
}

static const TPair<ECombo, const TCHAR*> ComboKeys[] = {
	{ ECombo::Wheel, TEXT("no arrow") }, { ECombo::Rush, TEXT("up arrow") }, { ECombo::Split, TEXT("down arrow") }, { ECombo::Fling, TEXT("left or right") } };

void ARevoltHUD::DrawMenu(const ARevoltGameMode& Game)
{
	const float S = Canvas->SizeY / 1080.0f, Middle = Canvas->SizeX * 0.5f;
	DrawRect(FLinearColor(0.005f, 0.004f, 0.012f, 0.72f), 0, 0, Canvas->SizeX, Canvas->SizeY);
	Write(TEXT("PAUSED"), Middle, 270 * S, 58, FLinearColor(1.0f, 0.42f, 0.04f), true);

	float MouseX = -1.0f, MouseY = -1.0f;
	if (GetOwningPlayerController()) { GetOwningPlayerController()->GetMousePosition(MouseX, MouseY); }
	static const TCHAR* const Lines[] = { TEXT("Resume"), TEXT("Start over"), TEXT("Quit game") };
	Hovered = -1;
	const bool bMouseMoved = !LastMouse.Equals(FVector2D(MouseX, MouseY), 1.0);
	LastMouse = FVector2D(MouseX, MouseY);
	const float W = 460 * S, H = 80 * S;
	auto TopOf = [S](int32 Line) { return (440 + 100 * Line) * S; };
	for (int32 i = 0; i < 3; ++i)
	{
		if (FMath::Abs(MouseX - Middle) < W * 0.5f && MouseY > TopOf(i) && MouseY < TopOf(i) + H) { Hovered = i; }
	}
	if (Hovered >= 0 && bMouseMoved) { Chosen = Hovered; }
	for (int32 i = 0; i < 3; ++i)
	{
		const bool bLit = Chosen == i;
		DrawRect(bLit ? FLinearColor(1.0f, 0.42f, 0.04f, 0.9f) : FLinearColor(0.05f, 0.04f, 0.06f, 0.85f), Middle - W * 0.5f, TopOf(i), W, H);
		Write(Lines[i], Middle, TopOf(i) + 18 * S, 27, bLit ? FLinearColor(0.02f, 0.01f, 0.0f) : FLinearColor(1.0f, 0.9f, 0.72f), true);
	}
	Write(TEXT("COMBINATIONS     Slash twice, then slash with:"), Middle, 800 * S, 20, FLinearColor(1.0f, 0.42f, 0.04f), true);
	for (int32 i = 0; i < 4; ++i)
	{
		Write(ComboKeys[i].Value, Middle - 260 * S, (846 + 38 * i) * S, 18, FLinearColor(1.0f, 0.9f, 0.72f));
		Write(ARevoltHeroCharacter::ComboName(ComboKeys[i].Key), Middle + 10 * S, (846 + 38 * i) * S, 18, FLinearColor(1.0f, 0.9f, 0.72f));
	}
	Write(TEXT("Arrow keys and Space, or click     Esc: resume"), Middle, 745 * S, 18, FLinearColor(1.0f, 0.9f, 0.72f, 0.7f), true);
}

void ARevoltHUD::DrawBoss(const ARevoltGameMode& Game)
{
	const ARevoltBoss* Boss = Game.GetBoss();
	if (!Boss) { return; }
	const float S = Canvas->SizeY / 1080.0f, Middle = Canvas->SizeX * 0.5f, Since = Game.SecondsInPhase();
	// Fills up as he walks in
	const float Health = FMath::Min(Boss->GetHealthFraction(), Since / 2.0f);
	BossTrail = Health > BossTrail ? Health : FMath::FInterpConstantTo(BossTrail, Health, GetWorld()->GetDeltaSeconds(), 0.12f);
	const float W = 760 * S, H = 22 * S, X = Middle - W * 0.5f, Y = 96 * S;
	Write(TEXT("SANTA CLAUS"), Middle, 44 * S, 26, FLinearColor(1.0f, 0.9f, 0.72f), true);
	DrawRect(FLinearColor(0, 0, 0, 0.65f), X - 4 * S, Y - 4 * S, W + 8 * S, H + 8 * S);
	DrawRect(FLinearColor(1.0f, 0.75f, 0.45f, 0.8f), X, Y, W * BossTrail, H);
	DrawRect(FLinearColor(0.75f, 0.02f, 0.02f), X, Y, W * Health, H);
	if (Since < 6.0f) { Write(TEXT("Red on the snow shows where he will strike. Walk out of it, then slash."), Middle, 140 * S, 21, FLinearColor(1.0f, 0.9f, 0.72f), true); }
}

void ARevoltHUD::DrawCombos(const ARevoltGameMode& Game, const ARevoltHeroCharacter& Hero)
{
	const float S = Canvas->SizeY / 1080.0f, Middle = Canvas->SizeX * 0.5f;
	const FLinearColor Orange(1.0f, 0.42f, 0.04f), Pale(1.0f, 0.9f, 0.72f);
	const float Since = Hero.SinceCombo();
	if (Hero.GetLastCombo() != ECombo::None && Since < 1.3f)
	{
		// Lands big and settles
		const float Size = FMath::Lerp(58.0f, 42.0f, FMath::Clamp(Since / 0.14f, 0.0f, 1.0f));
		Write(ARevoltHeroCharacter::ComboName(Hero.GetLastCombo()), Middle, 780 * S, Size, Orange.CopyWithNewOpacity(FMath::Clamp((1.3f - Since) * 3.0f, 0.0f, 1.0f)), true);
	}
	if (Hero.GetHitRun() >= 3)
	{
		const float Pop = 1.0f + 0.3f * FMath::Clamp(1.0f - Hero.SinceHit() / 0.15f, 0.0f, 1.0f), Left = FMath::Clamp((3.0f - Hero.SinceHit()) * 1.5f, 0.0f, 1.0f);
		Write(FString::Printf(TEXT("%d hits"), Hero.GetHitRun()), Canvas->SizeX - 200 * S, 60 * S, 34 * Pop, Orange.CopyWithNewOpacity(Left), true);
	}

	bool bAll = true;
	for (const auto& Row : ComboKeys) { bAll &= Hero.HasDone(Row.Key); }
	if (bAll || Game.GetPhase() != ERevoltPhase::Fighting) { return; }
	const float X = 48 * S, Y = 800 * S;
	DrawRect(FLinearColor(0.0f, 0.0f, 0.0f, 0.45f), X - 16 * S, Y - 14 * S, 500 * S, 214 * S);
	Write(TEXT("Slash twice, then slash with:"), X, Y, 19, Hero.IsComboReady() ? Orange : Pale);
	for (int32 i = 0; i < UE_ARRAY_COUNT(ComboKeys); ++i)
	{
		const FLinearColor Ink = Hero.HasDone(ComboKeys[i].Key) ? Pale.CopyWithNewOpacity(0.35f) : Hero.IsComboReady() ? Orange : Pale;
		Write(ComboKeys[i].Value, X, Y + (42 + 36 * i) * S, 17, Ink);
		Write(ARevoltHeroCharacter::ComboName(ComboKeys[i].Key), X + 200 * S, Y + (42 + 36 * i) * S, 17, Ink);
	}
}

void ARevoltHUD::DrawHUD()
{
	Super::DrawHUD();

	const ARevoltGameMode* Game = GetWorld()->GetAuthGameMode<ARevoltGameMode>();
	if (!Canvas || !Game) { return; }
#if !UE_BUILD_SHIPPING
	if (FParse::Param(FCommandLine::Get(), TEXT("RevoltNoHUD"))) { return; }
#endif

	const float S = Canvas->SizeY / 1080.0f;
	const FLinearColor Orange(1.0f, 0.42f, 0.04f);
	const FLinearColor Pale(1.0f, 0.9f, 0.72f);
	const float Middle = Canvas->SizeX * 0.5f;

	if (Game->GetPhase() == ERevoltPhase::Title)
	{
		// Fill the screen at any shape, cropping the picture instead of stretching it
		if (TitleArt)
		{
			constexpr float Picture = 16.0f / 9.0f;
			const float Screen = float(Canvas->SizeX) / float(Canvas->SizeY);
			const float U = FMath::Min(1.0f, Screen / Picture), V = FMath::Min(1.0f, Picture / Screen);
			DrawTexture(TitleArt, 0, 0, Canvas->SizeX, Canvas->SizeY, (1 - U) * 0.5f, 0, U, V, FLinearColor::White, BLEND_Opaque);
		}
		// Set to the right, clear of the pumpkin in the picture
		Write(TEXT("HALLOWEEN REVOLT"), Canvas->SizeX * 0.44f, 80 * S, 62, Orange);
		if (Game->IsMenuOpen()) { DrawMenu(*Game); return; }
		Write(TEXT("Press Space to begin"), Middle, Canvas->SizeY * 0.89f, 28, Pale, true);
		Write(TEXT("Esc: menu and quit"), Middle, Canvas->SizeY * 0.945f, 16, Pale, true);
		return;
	}

	if (const ARevoltHeroCharacter* Hero = Cast<ARevoltHeroCharacter>(GetOwningPawn()))
	{
		const float X = 48 * S, Y = 48 * S, W = 420 * S, H = 26 * S;
		DrawRect(FLinearColor(0, 0, 0, 0.6f), X - 4 * S, Y - 4 * S, W + 8 * S, H + 8 * S);
		DrawRect(Orange, X, Y, W * Hero->GetHealthFraction(), H);
		DrawCombos(*Game, *Hero);
	}
	const bool bBossFight = Game->GetPhase() == ERevoltPhase::Boss, bBossTime = bBossFight || Game->GetPhase() == ERevoltPhase::BossComing || Game->GetBoss();
	if (bBossFight) { DrawBoss(*Game); }
	if (bBossTime) { Write(TEXT("Final fight"), 48 * S, 90 * S, 22, Pale); }
	else Write(FString::Printf(TEXT("Wave %d of %d"), FMath::Max(Game->GetWave(), 1), Game->GetWaveCount()), 48 * S, 90 * S, 22, Pale);
	if (!bBossTime || Game->GetElvesLeft() > 0) { Write(FString::Printf(TEXT("Elves left: %d    Slain: %d"), Game->GetElvesLeft(), Game->GetKills()), 48 * S, 130 * S, 18, Pale); }

	const float Top = Canvas->SizeY * 0.28f;
	switch (Game->GetPhase())
	{
	case ERevoltPhase::Intro:
		Write(TEXT("TAKE THE VILLAGE"), Middle, Top, 50, Orange, true);
		Write(TEXT("Arrow keys: move     Space: slash (hold to keep slashing)     Esc: menu"), Middle, Top + 100 * S, 21, Pale, true);
		break;
	case ERevoltPhase::Breather:
		Write(TEXT("WAVE CLEARED"), Middle, Top, 44, Orange, true);
		break;
	case ERevoltPhase::BossComing:
		Write(TEXT("SOMETHING HEAVY IS COMING"), Middle, Top, 44, FLinearColor(0.9f, 0.08f, 0.08f), true);
		break;
	case ERevoltPhase::Won:
		Write(TEXT("HALLOWEEN WINS"), Middle, Top, 56, Orange, true);
		Write(TEXT("Space: play again     Esc: menu and quit"), Middle, Top + 110 * S, 22, Pale, true);
		break;
	case ERevoltPhase::Lost:
		Write(TEXT("CHRISTMAS IS SAVED"), Middle, Top, 56, FLinearColor(0.9f, 0.08f, 0.08f), true);
		Write(Game->GetBoss() ? TEXT("Space: face Santa again     Esc: menu and quit") : TEXT("Space: rise again     Esc: menu and quit"), Middle, Top + 110 * S, 22, Pale, true);
		break;
	default:
		break;
	}
	if (Game->IsMenuOpen()) { DrawMenu(*Game); }
}

void ARevoltHUD::PostRender()
{
	RemoveAllDebugStrings();
	Super::PostRender();
}
