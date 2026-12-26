# Picture prompts

The pictures were made with Google's Nano Banana 3. Any image model that can take a reference picture works.

## Round one: hero, face and title

Save each one in `Art/Generated/` under the file name given.

### 1. Jack-o'-lantern face: `pumpkin_face.png`, square, 2048 x 2048

> Flat black and white stencil of a menacing jack-o'-lantern face, front view, perfectly centered and symmetrical. Two sharp slanted triangular eyes, a small triangular nose, and a wide jagged grin with uneven pointed teeth. Pure white cut-out shapes on a pure solid black background. Crisp hard edges, no gradients, no shading, no texture, no pumpkin outline, no text, no border. The face fills about 70 percent of the frame.

### 2. Hero design: `hero_front.png`, portrait, at least 1024 x 1536

> Full-body character design of a sinister scarecrow with a carved pumpkin head, for a third-person action game. Front view, standing straight in a relaxed A-pose with arms held slightly away from the body, empty hands, fingers visible, feet shoulder-width apart. Tall and lean, human proportions. Glowing orange eyes and jagged grin, frayed burlap tunic with crude stitching, tattered dark brown coat ending at mid-thigh, rope belt, straw poking out at the wrists, collar and boots. Realistic worn fabric and pumpkin skin, muted browns with orange glow. Plain light grey background, even soft lighting, no shadows, no weapon, no text, whole body in frame with space around it.

Then make `hero_back.png` using image 1 as the reference:

> The exact same character, same pose, same proportions, same clothing, same scale and lighting, seen directly from behind. Plain light grey background, no text.

### 3. Title screen: `title_art.png`, landscape 16:9, at least 1920 x 1080

> Cinematic wide key art for a dark comedy horror action game. A pumpkin-headed scarecrow seen from behind, holding a long scythe, stands at the edge of a snowy Christmas village at night. Warm windows and string lights glow ahead, and a crowd of small elves with toy weapons faces him from the square under a giant decorated Christmas tree. Orange embers drift from the scarecrow and melt the snow around his boots. Cold blue moonlight against warm orange glow, light fog, falling snow. The upper third is quiet dark sky left empty for a title. No text, no logo, no blood.

## Round two: realistic elves and houses

Attach `Art/Generated/title_art.jpg` as the style reference for every picture. Save the results in `Art/Generated/`.
Plain backgrounds and straight-on views matter: they decide how good the 3D models are.

### 1. Elf brawler: `elf_a_front.png`, portrait, at least 1024 x 1536

> Full-body character design of a vicious Christmas elf from the attached artwork, for a realistic dark fantasy action game. Front view, standing straight in a relaxed A-pose, arms held away from the body, empty open hands with fingers visible, feet shoulder-width apart. Short and stocky, about four heads tall. Weathered adult face with wrinkles, a crooked nose, long pointed ears, a snarling grin with uneven teeth and angry eyes. Worn green wool tunic with frayed red trim, thick leather belt with a tarnished brass buckle, dirty striped stockings, battered leather boots with curled toes, red and white knitted hat with a small bell. Realistic skin pores, wool and leather texture, film-quality detail, not a cartoon. Plain light grey background, even soft lighting, no shadows, no weapon, no text, whole body in frame with space around it.

Then `elf_a_back.png`, using the front picture as the reference:

> The exact same character, same pose, proportions, clothing, scale and lighting, seen directly from behind. Plain light grey background, no text.

### 2. Elf scout: `elf_b_front.png` and `elf_b_back.png`

Same prompt as the brawler, but replace the build, face and clothing with:

> Short and wiry with a gaunt face, sunken eyes, a patchy grey beard and long pointed ears. Patched dark red wool coat over a stitched leather vest, rope belt with small pouches, fingerless gloves, wrapped cloth leggings, worn boots, drooping green felt hat.

### 3. Houses: `house_a_front.png`, `house_b_front.png`, `house_c_front.png`, landscape or square, at least 1536 px

> A single old half-timbered village house from the attached artwork, isolated, for a realistic video game. Straight-on front view at eye level, no perspective distortion, whole building in frame with space around it. Dark weathered oak beams, aged cream plaster with cracks and stains, rough stone base, heavy wooden door, small leaded windows. Thick, uneven snow on the steep roof, snow on the sills and icicles under the eaves. Photorealistic materials. Plain light grey background, even soft lighting, no trees, no ground, no people, no glow, no text.

- **House A:** add "tall narrow two-storey house with an overhanging upper floor and a brick chimney".
- **House B:** add "wide low cottage with a small covered porch and a dormer window".
- **House C:** add "village shop with a wooden awning, a large shop window and a hanging blank sign".

For each one, also make a side view (`house_a_side.png` and so on), using the front picture as the reference:

> The exact same building seen straight-on from its left side, same materials, snow, scale and lighting. Plain light grey background, no text.

## Round three: Santa, the final boss

Attach `Art/Generated/elf_a_front.jpg` as the style reference, so Santa and the elves look like they belong together.
Portrait, at least 1024 x 1536. Save the results in `Art/Generated/`.

### 1. `santa_front.jpg`

> Full-body character design of a monstrous Santa Claus, the final boss of a realistic dark fantasy action game, in the same photorealistic style as the attached elf. Front view, standing straight in a relaxed A-pose, arms held well away from the body, big empty open hands with every finger visible, legs apart with a clear gap between them. A towering, hulking old man with huge shoulders, a massive barrel belly, thick arms and heavy fists, about six heads tall. Furious weathered face with deep wrinkles, a broken red nose, pale icy blue eyes, a snarl showing yellowed teeth, frostbitten grey skin at the cheeks and knuckles. Matted grey-white beard, crusted with ice, that ends at the upper chest. Torn, filthy dark red wool coat that ends at mid-thigh, with dirty matted fur trim, crude stitches and singed edges. Wide cracked black leather belt with a big tarnished iron buckle, a short rusty chain hanging from it, dark wool trousers, huge iron-shod black boots, a ragged red hat with fur trim lying close against the head. Realistic skin pores, wool, fur and leather texture, film-quality detail, not a cartoon. Plain light grey background, even soft lighting, no shadows, no weapon, no sack, no text, no blood, whole body in frame with space around it.

### 2. `santa_back.jpg`, with the finished front picture attached as the reference

> The exact same character, same pose, proportions, clothing, scale and lighting, seen directly from behind. Plain light grey background, no text.

### What to check before sending them

- Arms clear of the body and a gap between the legs. Otherwise the 3D model fuses them together.
- The beard stops at the chest and the coat stops above the knees, so he can move without them stretching.
- Nothing in his hands, and nothing cut off at the edges.
