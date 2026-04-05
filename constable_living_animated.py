#!/usr/bin/env python3
"""
constable_living_animated.py
Generate 30 Constable-style paintings, each with a living creature as the
animation anchor. Animate all with Wan 2.2 i2v. Loop each 5s clip to fill
~40s. Assemble 20-minute video with Beethoven Pastoral.

KEY INSIGHT: including a person, animal, or boat in every image gives Wan
a natural motion anchor — far better animated results than empty landscapes.
"""

import base64
import os
import subprocess
import sys
import time
from pathlib import Path

import requests

# ── Paths ────────────────────────────────────────────────────────────────────
IMAGES_DIR    = Path("/opt/vidcreate/images/constable-living")
MUSIC         = Path("/opt/vidcreate/input_videos/music/beethoven-pastoral.mp3")
OUTPUT        = Path("/opt/vidcreate/output/constable-living/english-living-animated.mp4")
TEMP_DIR      = Path("/opt/vidcreate/temp/constable-living")
WAN_CACHE_DIR = Path("/opt/vidcreate/output/constable-living/wan_cache")

WIDTH, HEIGHT, FPS = 1920, 1080, 30
TOTAL_DURATION = 1200  # 20 minutes

# ── RunPod ───────────────────────────────────────────────────────────────────
RUNPOD_API_KEY    = os.environ["RUNPOD_API_KEY"]
SEEDREAM_ENDPOINT = "seedream-v4-t2i"
WAN_ENDPOINT      = "wan-2-2-i2v-720"
WAN_DURATION      = 5

IMAGE_SUFFIX = (
    "Oil painting, John Constable style, romantic English landscape, "
    "dramatic clouds, dappled sunlight, rich earthy tones, warm golden light, "
    "masterwork quality, 4K detail, landscape format 16:9, 1820s era."
)

# ── 30 scenes — every one has a living creature as the animation anchor ───────
SCENES = [
    {
        "slug": "01-farmer-ploughing",
        "image_prompt": "A farmer with two great Shire horses ploughing a rich brown Suffolk field in autumn. The farmer walks behind the plough, the horses strain forward. Rooks follow in the furrows. Rolling hills and a farmhouse beyond. Constable oil painting.",
        "wan_prompt": "Farmer and Shire horses ploughing gently animated. The great horses step slowly forward across the field. The farmer walks steadily behind them. Rooks flutter and land in the fresh furrows. Autumn trees sway in a light breeze behind. Slow, pastoral, painterly.",
    },
    {
        "slug": "02-narrowboat-canal",
        "image_prompt": "A painted narrowboat gliding slowly along a tranquil English canal. A woman stands on the stern, a man walks the towpath leading the horse. Weeping willows trail in the water. Lock gates ahead. Constable oil painting.",
        "wan_prompt": "Narrowboat glides slowly along the canal, gently animated. The towpath horse walks steadily forward. The woman on the stern sways very slightly with the motion. Willows trail in the water. Ripples spread from the bow. Serene, slow, painterly.",
    },
    {
        "slug": "03-children-kites",
        "image_prompt": "Three children flying kites on a breezy English hillside. Colourful kites high in a dramatic sky of white and grey clouds. Long grass bends in the wind. A dog runs excitedly below. Constable oil painting.",
        "wan_prompt": "Children and kites on a hillside, gently animated. Kites pull and dip in the gusting wind. Children run and lean back on their strings. The dog bounds across the grass. Long grass and wildflowers sway strongly in the wind. Energetic, joyful, painterly.",
    },
    {
        "slug": "04-victorian-lovers-lane",
        "image_prompt": "A Victorian couple walking arm in arm along a dappled country lane. The lady in a full crinoline dress, the gentleman in top hat. Old oak trees form a canopy overhead. Bluebells in the verge. Constable oil painting.",
        "wan_prompt": "Victorian couple strolling down a country lane, gently animated. The couple walk slowly forward. Leaves flutter down from the oak canopy above. Light shifts through the trees creating moving dappled shadows. Bluebells sway softly in the verge. Romantic, gentle, painterly.",
    },
    {
        "slug": "05-shepherd-downs",
        "image_prompt": "A shepherd with his crook on rolling English chalk downs, his flock of sheep spread across the hillside below him. His sheepdog sits at his heel. Wide sky with cumulus clouds. Constable oil painting.",
        "wan_prompt": "Shepherd on the downs, gently animated. The shepherd stands still as sheep graze and move slowly across the hillside below. His sheepdog turns its head slightly. Great clouds drift slowly overhead casting moving shadows. Peaceful, wide, painterly.",
    },
    {
        "slug": "06-milkmaid-cows",
        "image_prompt": "A milkmaid carrying a wooden yoke and pails crossing an English meadow at dawn. Cows stand in the morning mist. Dew on the grass. A farmhouse glows warmly in the distance. Constable oil painting.",
        "wan_prompt": "Milkmaid crossing the meadow at dawn, gently animated. The milkmaid walks slowly forward, pails swaying on the yoke. Cows shift position slowly in the mist. Morning mist drifts softly across the grass. Warm light grows slowly on the farmhouse. Peaceful, pastoral, painterly.",
    },
    {
        "slug": "07-children-river",
        "image_prompt": "Children paddling and playing in a clear shallow English river in summer. Bare feet, rolled-up stockings. An older girl sits on the bank watching. Willows and meadows beyond. Constable oil painting.",
        "wan_prompt": "Children playing in the river, gently animated. Children splash and move in the shallow water. The girl on the bank shifts slightly. River water ripples and sparkles in the sunlight. Willows sway gently in a light summer breeze. Joyful, summery, painterly.",
    },
    {
        "slug": "08-fisherman-riverbank",
        "image_prompt": "An old fisherman sitting on the bank of a wide English river, fishing rod extended over the water. A basket beside him. Dragonflies, lily pads, water meadows beyond. Constable oil painting, afternoon light.",
        "wan_prompt": "Old fisherman on the riverbank, gently animated. The fisherman sits patiently, fishing line dips very slightly in the current. Lily pads rock gently on the water surface. Dragonflies dart. Ripples spread slowly on the river. Tranquil, warm, painterly.",
    },
    {
        "slug": "09-lady-parasol-garden",
        "image_prompt": "A Victorian lady with a white parasol standing in a walled English garden full of roses in full bloom. She reads a letter. Bees among the flowers. Stone walls covered in climbing roses. Constable oil painting.",
        "wan_prompt": "Victorian lady in the rose garden, gently animated. The lady reads her letter, turning a page very slightly. Her parasol tips slightly in a light breeze. Rose petals drift slowly from blooms. Bees move lazily among the flowers. Roses sway in the gentle air. Peaceful, elegant, painterly.",
    },
    {
        "slug": "10-haymakers-field",
        "image_prompt": "Haymakers at work in a vast golden English field in midsummer. Men and women raking and stacking hay. A wagon loaded with hay. Children playing among the haystacks. Constable oil painting.",
        "wan_prompt": "Haymakers working in the golden field, gently animated. Workers move slowly, raking hay. The loaded wagon stands still while trees beyond sway in a warm breeze. Children run between the haystacks. Swallows dart overhead. Golden light, pastoral, painterly.",
    },
    {
        "slug": "11-fox-hunt",
        "image_prompt": "A fox hunt passing through an English landscape. Red-jacketed riders on horses, hounds streaming ahead across a meadow. A stone wall to jump. Rolling countryside beyond. Constable oil painting.",
        "wan_prompt": "Fox hunt moving through the landscape, gently animated. Horses and riders move forward slowly. Hounds run ahead, tails wagging. Trees and hedgerows along the lane sway in the morning air. A crow takes flight from a fence post. Motion, energy, painterly.",
    },
    {
        "slug": "12-thames-watermen",
        "image_prompt": "Watermen rowing a skiff on the Thames at dawn. London Bridge in the soft morning mist behind them. Other wherries and barges on the wide river. Reflections in the still water. Constable oil painting.",
        "wan_prompt": "Watermen rowing on the Thames at dawn, gently animated. The oarsmen row slowly, oars dipping and rising through the water. Ripples spread from the oars. Morning mist drifts above the water surface. Soft golden dawn light grows slowly. Purposeful, atmospheric, painterly.",
    },
    {
        "slug": "13-picnic-meadow",
        "image_prompt": "A Victorian family picnic in a lush English meadow beside a stream. Parents relaxing on a rug, children chasing butterflies. A parasol, a hamper. Wildflowers all around. Constable oil painting.",
        "wan_prompt": "Victorian family picnic gently animated. Children chase butterflies across the meadow. Parents shift lazily on the picnic rug. A parasol sways slightly in the breeze. Wildflowers nod and sway. The stream beyond ripples in the sunlight. Relaxed, warm, painterly.",
    },
    {
        "slug": "14-canoe-quiet-river",
        "image_prompt": "A gentleman in a canoe on a quiet English river, paddling through a tunnel of overhanging willows. Perfect still reflections broken by gentle ripples. Dragonflies. Constable oil painting.",
        "wan_prompt": "Gentleman canoeist on the quiet river, gently animated. The canoe glides slowly forward through hanging willow branches. Paddle dips gently into the water, sending slow ripples outward. Willow branches sway and trail. Dragonflies dart. Still, peaceful, painterly.",
    },
    {
        "slug": "15-children-village-green",
        "image_prompt": "Victorian children playing on a village green — hoops, spinning tops, a game of tag. Ancient elm trees around the green. A church beyond. A nanny on a bench watching. Constable oil painting.",
        "wan_prompt": "Victorian children playing on the village green, gently animated. Children run and chase each other across the grass. Elm trees sway overhead. The nanny shifts slightly on the bench. A hoop rolls. Clouds drift past the church tower. Lively, joyful, painterly.",
    },
    {
        "slug": "16-lady-sketching-oak",
        "image_prompt": "A young Victorian lady sketching under a vast ancient English oak tree. Her sketchbook open, pencil in hand. Looking out over a river valley. Cows in the distant meadow. Constable oil painting.",
        "wan_prompt": "Lady sketching under the oak tree, gently animated. The lady's hand moves very slightly as she draws. Ancient oak boughs sway gently overhead, dappled light moving across her. Distant cows shift slowly. A breeze stirs the pages of her sketchbook. Peaceful, creative, painterly.",
    },
    {
        "slug": "17-farmwife-geese",
        "image_prompt": "A farmer's wife in a bonnet scattering grain to a gaggle of white geese by a farmyard pond. Ducks on the pond. A thatched farmhouse behind her. Apple trees in blossom. Constable oil painting.",
        "wan_prompt": "Farmer's wife feeding geese, gently animated. Geese jostle and move eagerly toward the scattered grain. Ducks on the pond ripple the water. The farmwife sways slightly as she throws grain. Apple blossom petals drift down. Charming, rural, painterly.",
    },
    {
        "slug": "18-lovers-clifftop",
        "image_prompt": "A Victorian couple standing on a dramatic clifftop above the sea, looking out at a sunset. The lady's dress and shawl stream in the wind. Waves crashing far below. Golden horizon. Constable oil painting.",
        "wan_prompt": "Victorian lovers on the clifftop, gently animated. The lady's dress and shawl blow dramatically in the sea wind. The gentleman's coat and hat catch the wind. Waves shimmer and crash distantly below. Sunset clouds drift and glow on the horizon. Romantic, dramatic, painterly.",
    },
    {
        "slug": "19-children-stream",
        "image_prompt": "Children building a small dam in a clear English country stream in summer. One child carries stones, another paddles. Dog sitting on the bank watching. Meadows and trees beyond. Constable oil painting.",
        "wan_prompt": "Children playing in the stream, gently animated. Children wade and move in the water, stones splashing. The dog on the bank wags its tail and shifts. Stream water flows and sparkles over the stones. Meadow flowers sway on the bank. Joyful, summery, painterly.",
    },
    {
        "slug": "20-garden-party",
        "image_prompt": "A grand Victorian garden party on the lawn of a country house. Ladies in fine summer dresses, gentlemen in top hats. A string quartet playing. Roses and marquee in the background. Constable oil painting.",
        "wan_prompt": "Garden party gently animated. Ladies and gentlemen move slowly on the lawn. The musicians sway slightly as they play. Rose bushes and topiary sway in a gentle summer breeze. The marquee fabric billows slightly. Parasols tilt in the light wind. Elegant, summery, painterly.",
    },
    {
        "slug": "21-fisherman-nets",
        "image_prompt": "Old fishermen mending nets on an English harbour wall. Boats bobbing at anchor. Seagulls wheeling overhead. Lobster pots stacked behind them. A salt-weathered coble. Constable oil painting.",
        "wan_prompt": "Fishermen mending nets on the harbour wall, gently animated. The fishermen's hands work slowly through the nets. Boats bob gently at anchor on the swell. Seagulls wheel and glide overhead. Net floats sway. Waves lap softly at the harbour wall. Weathered, coastal, painterly.",
    },
    {
        "slug": "22-horse-cart-road",
        "image_prompt": "A farmer driving a horse and cart along a muddy English country road in autumn. Hedgerows turning gold and russet on each side. A milkmaid steps aside to let them pass. Church in the village ahead. Constable oil painting.",
        "wan_prompt": "Horse and cart on the country road, gently animated. The horse walks steadily forward, head nodding. The cart rocks slowly on the road. Hedgerow leaves flutter in the horse's passing. The milkmaid waves. Autumn trees sway overhead. Warm, rural, painterly.",
    },
    {
        "slug": "23-blackberry-picking",
        "image_prompt": "Victorian children picking blackberries from a thick hedgerow in early autumn. A little girl holds a basket, a boy reaches high for the best berries. Stained fingers, purple lips. Golden light. Constable oil painting.",
        "wan_prompt": "Children picking blackberries, gently animated. Children reach and pick slowly through the hedgerow. Bramble branches sway slightly. Autumn light glows through the leaves. A few berries drop. A robin perches on a branch nearby watching. Warm, autumnal, painterly.",
    },
    {
        "slug": "24-ice-skating-pond",
        "image_prompt": "A Victorian winter scene. A couple ice skating on a frozen village pond. Other skaters, a brazier with chestnut sellers, children sliding. Snow on the rooftops. Constable oil painting.",
        "wan_prompt": "Ice skating on the frozen pond, gently animated. Skaters glide slowly across the ice. The couple move together gracefully. Brazier smoke drifts upward in the cold air. Snow falls very softly. Lantern light glows warmly on the ice. Magical, wintry, painterly.",
    },
    {
        "slug": "25-shepherdess-spring",
        "image_prompt": "A young shepherdess with a crook in a spring meadow full of wildflowers and newborn lambs. Lambs gambol around her feet. Blossom trees beyond. Bright spring sky. Constable oil painting.",
        "wan_prompt": "Shepherdess with lambs in the spring meadow, gently animated. Lambs bounce and skip around the shepherdess. She smiles and turns slightly. Wildflowers and meadow grass sway in a warm spring breeze. Blossom petals drift down from the trees. Joyful, fresh, painterly.",
    },
    {
        "slug": "26-canoeist-misty-dawn",
        "image_prompt": "A lone canoeist on a misty English river at dawn. Still dark water, mist rising. Willows draped to the waterline. Reflections perfect. A heron stands on the far bank. Constable oil painting, dawn light.",
        "wan_prompt": "Lone canoeist on the misty river at dawn, gently animated. The canoe glides very slowly forward. Paddle dips quietly sending circular ripples. Mist swirls gently on the water surface. The heron shifts its weight on the far bank. Dawn light grows slowly, golden. Still, ethereal, painterly.",
    },
    {
        "slug": "27-beach-sandcastles",
        "image_prompt": "Victorian children building sandcastles on an English beach. Parents watching from deckchairs. Moated castles with flags. Cliffs behind. Waves breaking gently. Buckets and spades. Constable oil painting.",
        "wan_prompt": "Children building sandcastles on the beach, gently animated. Children dig and pat sand busily. Waves break gently and wash up the sand. Parents on deckchairs move slightly. The children's flags on the sandcastles flutter in the sea breeze. Joyful, coastal, painterly.",
    },
    {
        "slug": "28-carriage-arrival",
        "image_prompt": "A grand Victorian carriage arriving at a country house up a long tree-lined drive. Horses at full trot, footman on the back. Staff waiting on the steps. Evening light. Constable oil painting.",
        "wan_prompt": "Victorian carriage arriving at the country house, gently animated. Horses trot forward steadily, manes flowing. The carriage rocks slightly on the drive. Trees lining the drive sway in the evening air. The waiting staff shift on the steps. Golden evening light warms the scene. Grand, atmospheric, painterly.",
    },
    {
        "slug": "29-farmer-chickens",
        "image_prompt": "A farmer scattering grain to chickens in a sunlit farmyard in summer morning light. Pigs in a sty beyond. A cat on the wall. Doves on the barn roof. Thatched farmhouse. Constable oil painting.",
        "wan_prompt": "Farmer feeding chickens in the farmyard, gently animated. Chickens move eagerly toward scattered grain, pecking. The farmer swings his arm scattering seed. Pigs move in the sty. The cat on the wall flicks its tail. Doves take off from the barn roof. Warm, rural, painterly.",
    },
    {
        "slug": "30-lovers-sunset-downs",
        "image_prompt": "A Victorian couple lying in long grass on the English downs, watching the sunset. Spread below them is a vast patchwork of fields, villages, and distant sea. Spectacular cloud colours. Constable oil painting.",
        "wan_prompt": "Victorian couple on the downs at sunset, gently animated. The couple shift slightly as they watch. Long grass and wildflowers sway gently around them. Spectacular sunset clouds drift and glow — amber, rose and violet. The vast countryside below is bathed in the fading light. Romantic, expansive, painterly.",
    },
]


# ── Helpers ───────────────────────────────────────────────────────────────────
def run(cmd: list[str], label: str = "") -> None:
    if label:
        print(f"  [{label}]", flush=True)
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        print(f"ERROR: {' '.join(cmd[:5])}", flush=True)
        print(result.stderr.decode(errors="replace")[-2000:], flush=True)
        sys.exit(1)


def image_to_base64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def runpod_submit(endpoint: str, payload: dict) -> str:
    resp = requests.post(
        f"https://api.runpod.ai/v2/{endpoint}/run",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {RUNPOD_API_KEY}"},
        json=payload, timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def runpod_poll(endpoint: str, job_id: str, timeout_s: int = 1200) -> dict:
    for attempt in range(timeout_s // 5):
        time.sleep(5)
        r = requests.get(
            f"https://api.runpod.ai/v2/{endpoint}/status/{job_id}",
            headers={"Authorization": f"Bearer {RUNPOD_API_KEY}"},
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()
        state = data.get("status", "")
        print(f"    [{attempt*5}s] {state}", flush=True)
        if state == "COMPLETED":
            return data
        if state in ("FAILED", "CANCELLED"):
            print(f"    RunPod {state}: {data}", flush=True)
            sys.exit(1)
    print(f"    ERROR: job {job_id} timed out", flush=True)
    sys.exit(1)


def generate_image(prompt: str, out_path: Path) -> None:
    if out_path.exists():
        print(f"    cached image: {out_path.name}", flush=True)
        return
    print(f"    Generating image via SeedDream...", flush=True)
    job_id = runpod_submit(SEEDREAM_ENDPOINT, {"input": {
        "prompt": f"{prompt} {IMAGE_SUFFIX}",
        "negative_prompt": "",
        "size": "1920*1080",
        "seed": -1,
        "enable_safety_checker": True,
    }})
    print(f"    Job ID: {job_id} — polling...", flush=True)
    result = runpod_poll(SEEDREAM_ENDPOINT, job_id)
    output = result.get("output", result)

    url = None
    if isinstance(output, dict):
        url = output.get("result") or output.get("url") or output.get("image_url")
    elif isinstance(output, str):
        url = output
    if not url:
        print(f"    ERROR: no image URL in output: {output}", flush=True)
        sys.exit(1)

    print(f"    Downloading image...", flush=True)
    img_data = requests.get(url, timeout=60).content
    suffix = ".jpg" if url.endswith(".jpg") else ".raw.jpg"
    raw = out_path.with_suffix(suffix)
    raw.write_bytes(img_data)
    run([
        "ffmpeg", "-y", "-i", str(raw),
        "-vf", "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080",
        str(out_path),
    ], label="img→png")
    raw.unlink(missing_ok=True)


def wan_animate(image_path: Path, prompt: str, out_path: Path) -> None:
    if out_path.exists():
        print(f"    cached wan: {out_path.name}", flush=True)
        return
    print(f"    Submitting to Wan 2.2 i2v...", flush=True)
    data_uri = f"data:image/png;base64,{image_to_base64(image_path)}"
    job_id = runpod_submit(WAN_ENDPOINT, {"input": {
        "prompt": prompt,
        "image": data_uri,
        "num_inference_steps": 30,
        "guidance": 5,
        "negative_prompt": "camera shake, zoom, pan, text, watermark, blur",
        "size": "1280*720",
        "duration": WAN_DURATION,
        "flow_shift": 5,
        "seed": -1,
        "enable_prompt_optimization": False,
        "enable_safety_checker": True,
    }})
    print(f"    Job ID: {job_id} — polling...", flush=True)
    result = runpod_poll(WAN_ENDPOINT, job_id)
    output = result.get("output", {})

    video_url = None
    if isinstance(output, str):
        video_url = output
    elif isinstance(output, dict):
        video_url = (output.get("video_url") or output.get("url")
                     or output.get("video") or output.get("result"))
    elif isinstance(output, list) and output:
        item = output[0]
        video_url = item if isinstance(item, str) else (item.get("url") or item.get("video_url"))

    if not video_url:
        print(f"    ERROR: No video URL in output: {output}", flush=True)
        sys.exit(1)

    print(f"    Downloading: {video_url[:80]}...", flush=True)
    raw = out_path.with_suffix(".raw.mp4")
    raw.write_bytes(requests.get(video_url, timeout=120).content)
    run([
        "ffmpeg", "-y", "-i", str(raw),
        "-vf", f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase:flags=lanczos,crop={WIDTH}:{HEIGHT},setsar=1",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-an", str(out_path),
    ], label="convert 720→1080p")
    raw.unlink(missing_ok=True)


def loop_to_duration(wan_path: Path, seg_path: Path, dur_each: float) -> None:
    run([
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-i", str(wan_path),
        "-t", str(dur_each),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-an", str(seg_path),
    ], label="loop to duration")


def main():
    n = len(SCENES)
    dur_each = TOTAL_DURATION / n

    print(f"=== Constable Living England — Fully Animated ===")
    print(f"Scenes: {n}  |  Duration each: {dur_each:.2f}s  |  Total: {TOTAL_DURATION}s ({TOTAL_DURATION//60}min)")
    print(f"Output: {OUTPUT}")
    print()

    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    WAN_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    segments = []

    for i, scene in enumerate(SCENES):
        slug = scene["slug"]
        img_path = IMAGES_DIR / f"{slug}.png"
        wan_path = WAN_CACHE_DIR / f"{slug}.mp4"
        seg_path = TEMP_DIR / f"seg_{i+1:03}.mp4"

        print(f"\nScene {i+1}/{n}: {slug}", flush=True)

        if seg_path.exists():
            print(f"  segment cached", flush=True)
            segments.append(seg_path)
            continue

        generate_image(scene["image_prompt"], img_path)
        wan_animate(img_path, scene["wan_prompt"], wan_path)
        loop_to_duration(wan_path, seg_path, dur_each)
        segments.append(seg_path)

    print(f"\nConcatenating {len(segments)} segments...", flush=True)
    concat_list = TEMP_DIR / "concat.txt"
    concat_list.write_text("\n".join(f"file '{s}'" for s in segments), encoding="utf-8")

    visual_track = TEMP_DIR / "visual_track.mp4"
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_list), "-c", "copy", str(visual_track),
    ], label="concat")

    probe = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(visual_track),
    ], capture_output=True, text=True)
    actual_duration = float(probe.stdout.strip())
    print(f"Visual track duration: {actual_duration:.1f}s", flush=True)

    print("Looping music...", flush=True)
    music_looped = TEMP_DIR / "music_looped.mp3"
    run([
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(MUSIC),
        "-t", str(actual_duration),
        "-c:a", "libmp3lame", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        str(music_looped),
    ], label="music loop")

    print("Muxing video + music...", flush=True)
    run([
        "ffmpeg", "-y",
        "-i", str(visual_track), "-i", str(music_looped),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-c:a", "aac", "-shortest",
        str(OUTPUT),
    ], label="mux")

    import shutil
    shutil.rmtree(TEMP_DIR)

    size_mb = OUTPUT.stat().st_size / 1024 / 1024
    print(f"\n=== DONE ===")
    print(f"Output: {OUTPUT} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()
