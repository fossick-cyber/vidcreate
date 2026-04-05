#!/usr/bin/env python3
"""
africa_by_country.py — Upbeat Africa country showcase videos.

10 countries, 7-10 clips each, 60+ seconds per video.

Pipeline per country:
  1. GPT-4.1-mini writes a punchy celebratory script (1 line per clip)
  2. OpenAI TTS narrates with fast excited energy
  3. ffmpeg trims/scales footage to portrait, concatenates, burns subs

Output: /opt/vidcreate/output/africa-by-country/<Country>.mp4
"""

import os, json, re, subprocess
from pathlib import Path
from openai import OpenAI

# ── Config ────────────────────────────────────────────────────────────────────
TEXT_MODEL = os.environ.get("OPENAI_TEXT_MODEL", "gpt-4.1-mini")
TTS_MODEL  = "gpt-4o-mini-tts"
TTS_VOICE  = "shimmer"
TTS_INSTR  = (
    "Friendly, upbeat British traveller telling mates about their trip. "
    "Warm, slightly self-deprecating, conversational and funny — not a "
    "polished presenter, just a person who had a brilliant time and can't "
    "stop talking about it. Fast, enthusiastic, genuine."
)

WIDTH, HEIGHT, FPS = 1080, 1920, 30

INPUT_DIR  = Path("/opt/vidcreate/input_videos/africa by country")
OUTPUT_DIR = Path("/opt/vidcreate/output/africa-by-country")
TEMP_DIR   = Path("/opt/vidcreate/temp/africa-by-country")

# ── Country → clips (Claude-grouped from filename analysis) ───────────────────
COUNTRY_CLIPS: dict[str, list[str]] = {
    "Algeria": [
        "Algiers_casbah_unesco_city_d16c0a504e.mp4",
        "Algeria_beauty__surprise_tassili_najjer_national_p_2bf66f2e3f.mp4",
        "Algerian_coastline_near_tipaza_0c7bbf15f3.mp4",
        "Algeria_food__life_algiers_traditional_home_a_gran_d6e77453c9.mp4",
        "Ghardaia_oasis_city_mzab_valley_d22e43f813.mp4",
        "Tuareg_camel_race_sahara_e6fb793a20.mp4",
        "Sahara_desert_dunes_at_sunset_5cc800aa11.mp4",
    ],
    "DR Congo": [
        "Dr_congo_broll_kinshasa_skyline_32b0e73f9a.mp4",
        "Aerial_view_congo_river_rainforest_115c656425.mp4",
        "Congo_river_ferry_packed_people_07ba4e2ecb.mp4",
        "Dr_congo_broll_mountain_gorillas_in_virunga_nation_7837b8540c.mp4",
        "Dr_congo_culture__funny_congolese_sapeurs__the_soc_fec056190f.mp4",
        "Dr_congo_food__life_kinshasa_openair_market_women__c80766c885.mp4",
        "Dr_congo_musicians_playing_soukous_8f57658fdc.mp4",
        "Okapi_deer_walking_rainforest_666e82af34.mp4",
        "Volcano_crater_glowing_orange_red_4f9ec33b18.mp4",
        "Mangrove_forests_with_canoes_144d2d321f.mp4",
    ],
    "Egypt": [
        "Egypt_beauty__surprise_great_pyramids_of_giza_at_s_3cf45a0673.mp4",
        "Cairo_at_night_from_above_e37c129d11.mp4",
        "Egypt_broll_abu_simbel_temple_carved_into_the_moun_613297b261.mp4",
        "Egyptian_felucca_sailboats_on_nile_d34b46aa8d.mp4",
        "Egypt_food__life_cairo_spice_market_in_khan_elkhal_1e267ca172.mp4",
        "Egyptian_people_in_luxor_village_80acdcd8b3.mp4",
        "Scuba_diving_red_sea_egypt_afa8b64e09.mp4",
        "White_desert_chalk_rock_formations_8668977703.mp4",
        "Camel_caravan_trekking_dune_ridge_db59f80e74.mp4",
    ],
    "Ethiopia": [
        "Addis_ababa_street_life_contrast_876646f202.mp4",
        "Churches_carved_into_rock_3a7459f78e.mp4",
        "Danakil_depression_at_sunset_7a1004f355.mp4",
        "Ethiopia_broll_blue_nile_falls_near_bahir_dar_powe_d4db3a5cc3.mp4",
        "Ethiopia_broll_gelada_monkeys_on_the_simien_mounta_a02d72a288.mp4",
        "Ethiopia_broll_harar_walled_city_at_dusk_hyena_man_9e36c19370.mp4",
        "Ethiopia_culture__funny_ethiopian_timkat_festival__0178316dc7.mp4",
        "Ethiopia_food__life_traditional_ethiopian_coffee_c_9c5bc74156.mp4",
        "Ethiopian_runners_training_at_dawn_fbea18acb7.mp4",
        "Omo_valley_tribal_people_traditions_e28943fb47.mp4",
    ],
    "Kenya": [
        "Nairobi_skyline_with_giraffes_b26cb4838d.mp4",
        "Kenya_beauty__surprise_hot_air_balloon_floating_si_79662e2ba3.mp4",
        "Kenya_broll_lake_nakuru_flamingos_hundreds_of_thou_bea217502b.mp4",
        "Elephants_walking_with_kilimanjaro_bcf7880acc.mp4",
        "Diani_beach_kenyan_coast_4c42e324fa.mp4",
        "Kenyan_tea_plantation_women_picking_91c783429a.mp4",
        "Kenyan_village_lamu_alleyways_8c2283e302.mp4",
        "Nairobi_street_food_scene_f8941fcf22.mp4",
        "Kenya_culture__funny_kenyan_runners_at_the_eldoret_65ad670e36.mp4",
    ],
    "Morocco": [
        "Morocco_beauty__surprise_chefchaouen_the_blue_city_41e6d6e8ad.mp4",
        "Fez_tanneries_dye_vats_ed6694705e.mp4",
        "Marrakech_riad_interior_courtyard_99c720377b.mp4",
        "Marrakech_food_stalls_at_night_8c180abd66.mp4",
        "Morocco_broll_atlas_mountains_village_berber_farme_e66174fee3.mp4",
        "Morocco_culture__funny_gnawa_musicians_performing__01fa1a5ac0.mp4",
        "Legzira_beach_stone_arches_c0c1dbed70.mp4",
    ],
    "Nigeria": [
        "Lagos_third_mainland_bridge_traffic_e77719972f.mp4",
        "Nigeria_culture__funny_energetic_afrobeats_dance_b_5f5fe247d1.mp4",
        "Nollywood_film_set_lagos_f0e74b70fb.mp4",
        "Nigeria_broll_traditional_yoruba_wedding_ceremony__cd77764370.mp4",
        "Kano_ancient_walled_city_aerial_32df92c1f1.mp4",
        "Idanre_hills_ondo_state_nigeria_4f6fd53f9f.mp4",
        "Nigeria_broll_nigerian_children_playing_football_b_e3af5f8f6d.mp4",
        "Nigeria_broll_closeup_portraits_of_nigerian_people_5e8c44214c.mp4",
        "Street_food_market_in_lagos_9beb57dec7.mp4",
        "Zuma_rock_aerial_view_sunset_a892cb641c.mp4",
    ],
    "Sudan": [
        "Meroe_pyramids_rising_from_desert_da2956c5df.mp4",
        "Khartoum_market_women_prepare_food_ba797d559a.mp4",
        "Sudan_broll_the_confluence_of_the_blue_and_white_n_8c2ae2e1b8.mp4",
        "Port_sudan_coral_reef_underwater_69ee184545.mp4",
        "Nubian_village_homes_women_children_5231140bdb.mp4",
        "Sudanese_craftsmen_in_omdurman_souk_ed41cb0737.mp4",
        "Sufi_whirling_dervishes_tomb_4d496253ca.mp4",
        "Sudan_broll_dinder_national_park_savanna_and_fores_ac15f3b0e3.mp4",
    ],
    "Tanzania": [
        "Mount_kilimanjaro_summit_dawn_d22db788a4.mp4",
        "Ngorongoro_crater_aerial_wildlife_900ffc11bf.mp4",
        "Stone_town_zanzibar_narrow_streets_8a711f1100.mp4",
        "Woman_walking_on_zanzibar_beach_e4a4abb111.mp4",
        "Tanzania_broll_chimpanzees_swinging_through_the_fo_619213dc7a.mp4",
        "Tanzania_culture__funny_maasai_warriors_performing_a60b3f87d6.mp4",
        "Swahili_woman_preparing_pilau_rice_5d4553214c.mp4",
        "Tanzanian_children_in_school_f3e163c9a3.mp4",
    ],
    "Uganda": [
        "Uganda_broll_mountain_gorilla_trekking_in_bwindi_i_1b1e276362.mp4",
        "Murchison_falls_powerful_waterfall_4fd98c66d4.mp4",
        "Uganda_broll_lake_victoria_at_sunrise_the_worlds_l_67ef75298e.mp4",
        "Whitewater_rafting_on_nile_c4815fc6e2.mp4",
        "Uganda_broll_rwenzori_mountains_snowcapped_peaks_t_94879900ba.mp4",
        "Uganda_broll_shoebill_stork_standing_motionless_in_05c9dfb929.mp4",
        "Kampala_rolex_street_food_vendor_8604fc885b.mp4",
        "Uganda_broll_ugandan_school_children_performing_tr_6bad719d7c.mp4",
        "Uganda_culture__funny_ugandan_baganda_kingdom_cere_6ea1859388.mp4",
    ],
}

# ── Helpers ───────────────────────────────────────────────────────────────────
client = OpenAI()

def ff(*args):
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + list(args)
    subprocess.run(cmd, check=True)

def probe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())

def clean_name(filename: str) -> str:
    """Turn a filename into a readable clip description for GPT."""
    name = filename.replace(".mp4", "")
    name = re.sub(r"_[a-f0-9]{8,}(\s*\(\d+\))?$", "", name)
    name = re.sub(r"__+", " — ", name)
    name = name.replace("_", " ")
    return name.strip()

def generate_script(country: str, clips: list[str], script_cache: Path) -> list[str]:
    """Call GPT to write narration lines. Returns list of strings (one per clip)."""
    if script_cache.exists():
        print(f"    [cached script]")
        return json.loads(script_cache.read_text())

    n = len(clips)
    descriptions = "\n".join(f"{i+1}. {clean_name(c)}" for i, c in enumerate(clips))

    prompt = f"""Write a TikTok travel script from the perspective of someone who just visited {country}, Africa for the first time.

The video shows {n} clips in this exact order:
{descriptions}

Voice: First person ("I", "me", "we"). Self-deprecating and slightly funny — they didn't quite know what to expect, made a few silly mistakes, got a bit overwhelmed, but ultimately had an amazing time and are clearly charmed by the place. Warm, honest, positive, human.

Requirements:
- Exactly {n} narration lines — one per clip, in order, matching each clip's content
- Each line: 2–3 sentences, 25–35 words
- Total word count: at least 200 words
- Tone: funny but genuine — like a friend telling you about their trip, not a polished presenter
- Include personal observations, mild self-deprecating humour, and real warmth for {country}
- Final line: an honest, warm conclusion — why they'd go back in a heartbeat
- NO hashtags, NO emojis

Return ONLY a valid JSON array of {n} strings. No markdown, no commentary."""

    print(f"    Writing script ({n} lines, 200+ words)...")
    resp = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.85,
    )
    raw = resp.choices[0].message.content.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    lines = json.loads(raw)
    if len(lines) != n:
        raise ValueError(f"GPT returned {len(lines)} lines, expected {n}")

    script_cache.write_text(json.dumps(lines, indent=2))
    return lines

def generate_tts(text: str, out: Path):
    resp = client.audio.speech.create(
        model=TTS_MODEL, voice=TTS_VOICE, input=text,
        response_format="mp3",
        extra_body={"instructions": TTS_INSTR},
    )
    out.write_bytes(resp.content)

def trim_clip(src: Path, duration: float, out: Path):
    """Scale clip to 1080×1920, loop if needed, trim to exact duration."""
    ff(
        "-stream_loop", "-1", "-i", str(src),
        "-t", str(duration + 0.2),
        "-vf", (
            f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={WIDTH}:{HEIGHT},fps={FPS}"
        ),
        "-an",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        str(out),
    )

def make_srt(scenes: list[tuple[str, float, float]]) -> str:
    """Build SRT with short 5-word chunks — TikTok-style bottom scroll."""
    def ts(s):
        h, m = int(s // 3600), int((s % 3600) // 60)
        sec, ms = int(s % 60), int((s % 1) * 1000)
        return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"

    CHUNK = 5   # words per subtitle card
    entries, idx = [], 1
    for text, scene_start, scene_end in scenes:
        words = text.split()
        total = len(words)
        scene_dur = scene_end - scene_start
        t = scene_start
        i = 0
        while i < total:
            chunk_words = words[i:i + CHUNK]
            chunk_dur = (len(chunk_words) / total) * scene_dur
            chunk_text = " ".join(chunk_words)
            entries.append(f"{idx}\n{ts(t)} --> {ts(t + chunk_dur)}\n{chunk_text}\n")
            t += chunk_dur
            i += CHUNK
            idx += 1
    return "\n".join(entries)

# ── Per-country pipeline ──────────────────────────────────────────────────────
def process_country(idx: int, total: int, country: str, clips: list[str]):
    safe = country.replace(" ", "_")
    out_path = OUTPUT_DIR / f"{safe}.mp4"
    ctemp = TEMP_DIR / safe
    ctemp.mkdir(parents=True, exist_ok=True)

    bar = "=" * 58
    print(f"\n{bar}")
    print(f"  [{idx}/{total}] {country.upper()}  ({len(clips)} clips)")
    print(bar)

    if out_path.exists():
        size_mb = out_path.stat().st_size // (1024 * 1024)
        print(f"  Already done ({size_mb} MB) — skipping. Delete to redo.")
        return

    # 1. Script
    script = generate_script(country, clips, ctemp / "script.json")
    total_words = sum(len(s.split()) for s in script)
    print(f"    Script ready  ({total_words} words across {len(script)} lines)")

    # 2. TTS + clip trim
    trimmed, audios, durations, texts = [], [], [], []
    for i, (clip_file, narration) in enumerate(zip(clips, script)):
        src = INPUT_DIR / clip_file
        audio_path  = ctemp / f"{i:02d}_tts.mp3"
        trimmed_path = ctemp / f"{i:02d}_clip.mp4"

        print(f"    [{i+1}/{len(clips)}] TTS + trim  — {clean_name(clip_file)}")

        # TTS
        if not audio_path.exists():
            generate_tts(narration, audio_path)
        dur = probe_duration(audio_path)

        # Trim clip
        if not trimmed_path.exists():
            trim_clip(src, dur, trimmed_path)

        trimmed.append(trimmed_path)
        audios.append(audio_path)
        durations.append(dur)
        texts.append(narration)

    total_dur = sum(durations)
    print(f"    All clips processed — total {total_dur:.1f}s")

    # 3. Concat video
    print(f"    Assembling video...")
    vid_list = ctemp / "concat_vid.txt"
    vid_list.write_text("\n".join(f"file '{p}'" for p in trimmed))
    concat_vid = ctemp / "concat_vid.mp4"
    ff("-f", "concat", "-safe", "0", "-i", str(vid_list),
       "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-an",
       str(concat_vid))

    # 4. Concat audio
    aud_list = ctemp / "concat_aud.txt"
    aud_list.write_text("\n".join(f"file '{p}'" for p in audios))
    concat_aud = ctemp / "concat_aud.mp3"
    ff("-f", "concat", "-safe", "0", "-i", str(aud_list),
       "-c:a", "libmp3lame", "-q:a", "2", str(concat_aud))

    # 5. SRT subtitles
    entries, t = [], 0.0
    for text, dur in zip(texts, durations):
        entries.append((text, t, t + dur))
        t += dur
    srt_path = ctemp / "subs.srt"
    srt_path.write_text(make_srt(entries))

    # 6. Mux + burn subs
    srt_esc = str(srt_path).replace("\\", "/")
    ff(
        "-i", str(concat_vid),
        "-i", str(concat_aud),
        "-vf", (
            f"subtitles={srt_esc}:"
            "force_style='FontName=Noto Sans,FontSize=14,Bold=1,"
            "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
            "Outline=2,Alignment=2,MarginV=40'"
        ),
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", str(out_path),
    )

    size_mb = out_path.stat().st_size // (1024 * 1024)
    print(f"\n  DONE  {country}  —  {total_dur:.1f}s  |  {size_mb} MB")
    print(f"  -> {out_path}")

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    countries = list(COUNTRY_CLIPS.keys())
    total_clips = sum(len(v) for v in COUNTRY_CLIPS.values())

    print("\n" + "=" * 58)
    print("  AFRICA BY COUNTRY — Upbeat Showcase Videos")
    print("=" * 58)
    print(f"  Countries : {len(countries)}")
    print(f"  Total clips: {total_clips}")
    print(f"  Output     : {OUTPUT_DIR}")
    print(f"  TTS voice  : {TTS_VOICE} via {TTS_MODEL}")
    print(f"  Script AI  : {TEXT_MODEL}")
    print("=" * 58)

    for i, country in enumerate(countries, 1):
        clips = COUNTRY_CLIPS[country]
        # Verify all clip files exist before starting
        missing = [c for c in clips if not (INPUT_DIR / c).exists()]
        if missing:
            print(f"\n  WARNING: {country} — missing clips:")
            for m in missing:
                print(f"    {m}")
            print(f"  Skipping {country}.")
            continue
        process_country(i, len(countries), country, clips)

    print("\n" + "=" * 58)
    print("  ALL DONE!")
    done = list(OUTPUT_DIR.glob("*.mp4"))
    total_size = sum(f.stat().st_size for f in done) // (1024 * 1024)
    print(f"  {len(done)} videos  |  {total_size} MB total")
    print("=" * 58 + "\n")

if __name__ == "__main__":
    main()
