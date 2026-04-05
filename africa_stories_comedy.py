#!/usr/bin/env python3
"""
africa_stories_comedy.py

50 funny ~68s TikTok videos.
Each video uses an "african stories" sketch clip as the primary hero,
filled out with relevant b-roll from africa hero, markets, food, rural,
comedy and nigeria folders.
Normal English narration. Dry-wit BBC-style comedy.
Outputs 1080x1920 (9:16). No speed-up — natural pace to fill 68s.

Run: python3 africa_stories_comedy.py
Env: OPENAI_API_KEY required. Reads /opt/vidcreate/env.sh if present.
Output: /opt/vidcreate/output/africa-stories-comedy/
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

def _load_env_sh(path: str) -> None:
    p = Path(path)
    if not p.exists():
        return
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

_load_env_sh("/opt/vidcreate/env.sh")

try:
    from openai import OpenAI
except ImportError as exc:
    raise SystemExit("pip install openai") from exc

# ── Config ────────────────────────────────────────────────────────────────────
OUTPUT_DIR = Path("/opt/vidcreate/output/africa-stories-comedy")
TEMP_DIR   = Path("/opt/vidcreate/temp/africa-stories-comedy")

WIDTH, HEIGHT, FPS = 1080, 1920, 30
SPEECH_SPEED = 1.0   # No speed-up — natural pace fills ~68s

TTS_MODEL = "gpt-4o-mini-tts"
TTS_VOICE = "onyx"
TTS_INSTRUCTIONS = (
    "Warm, dry-wit comedy narrator. Deadpan British delivery with genuine affection. "
    "Like a wildlife documentary presenter, but the wildlife is African family drama. "
    "Measured pace — let the funny lines breathe. Confident. Slightly conspiratorial. "
    "Hit punchlines cleanly and move on."
)

# ── Clip directories ──────────────────────────────────────────────────────────
D_STORIES  = Path("/opt/vidcreate/input_videos/african stories")
D_HERO     = Path("/opt/vidcreate/input_videos/africa hero")
D_COMEDY   = Path("/opt/vidcreate/input_videos/african comedy")
D_FOOD     = Path("/opt/vidcreate/input_videos/african food")
D_MARKETS  = Path("/opt/vidcreate/input_videos/african markets")
D_RURAL    = Path("/opt/vidcreate/input_videos/rural africa")
D_NIGERIA  = Path("/opt/vidcreate/input_videos/nigeria")

# ── Clip map: slug → (directory, filename) ────────────────────────────────────
CLIP_MAP: dict[str, tuple[Path, str]] = {
    # ── African Stories (hero clips) ──────────────────────────────────────────
    "church_usher_a":   (D_STORIES, "African_church_usher_takes_role_far_too_seriously__ab0ac80774.mp4"),
    "church_usher_b":   (D_STORIES, "African_church_usher_takes_role_far_too_seriously__d3b1147c0c.mp4"),
    "grandma_lies":     (D_STORIES, "African_grandmother_catches_lies_ce1d0ea71d.mp4"),
    "mum_food":         (D_STORIES, "African_mum_eats_everyones_food_c0b6183af6.mp4"),
    "roommate_mid":     (D_STORIES, "African_roommate_cooks_mysterious_midnight_meal_wi_734f6d008c.mp4"),
    "auntie_voice":     (D_STORIES, "Auntie_weaponises_voice_notes_ab2b785209.mp4"),
    "barber_disaster":  (D_STORIES, "Barber_creates_haircut_disaster_e6d7d6e554.mp4"),
    "barber_celeb":     (D_STORIES, "Barber_promises_celebrity_haircut_9a1d25f4e7.mp4"),
    "city_gf":          (D_STORIES, "City_girlfriend_visits_rural_home_84c9fe16a4.mp4"),
    "dancer":           (D_STORIES, "Congolese_dancer_joins_casual_party_and_completely_231f478049.mp4"),
    "cousin_abroad":    (D_STORIES, "Cousin_returns_from_abroad_pretending_local_food_n_f0b580c881.mp4"),
    "dad_repair":       (D_STORIES, "Dad_starts_home_repair_chaos_435087648f.mp4"),
    "driver_lost":      (D_STORIES, "Driver_gets_lost_everywhere_e4dc827644.mp4"),
    "father_no_gps":    (D_STORIES, "Father_refuses_gps_leading_family_36af11c43b.mp4"),
    "gen_king":         (D_STORIES, "Generator_owner_acts_like_king_35bec1fbdf.mp4"),
    "goat_meeting":     (D_STORIES, "Goat_interrupts_family_meeting_9e2ba6e19a.mp4"),
    "office_guy":       (D_STORIES, "Kenyan_office_worker_acts_important_2a8608ff21.mp4"),
    "football_expert":  (D_STORIES, "Local_football_expert_predicts_every_match_wrong_w_df4aefc140.mp4"),
    "borrow_clothes":   (D_STORIES, "Man_borrows_clothes_for_inlaws_62159d7e90.mp4"),
    "food_mild":        (D_STORIES, "Man_insists_food_mild_a0e987898c.mp4"),
    "gym_man":          (D_STORIES, "Man_joins_gym_becomes_philosopher_3f412c9dcf.mp4"),
    "biz_words":        (D_STORIES, "Man_overuses_business_words_04c02c1095.mp4"),
    "fufu_chaos":       (D_STORIES, "Man_pounds_fufu_loses_control_9500fbedb9.mp4"),
    "fufu_bad":         (D_STORIES, "Man_pounds_fufu_poorly_ceb4b4a288.mp4"),
    "market_w1":        (D_STORIES, "Market_woman_defeats_customer_6a0416f5aa.mp4"),
    "market_w2":        (D_STORIES, "Market_woman_dominates_customer_012cd57bd2.mp4"),
    "meat_war":         (D_STORIES, "Meat_causes_war_at_dinner_9741bd9498.mp4"),
    "minibus":          (D_STORIES, "Minibus_conductor_acts_like_travel_route_is_luxury_b63858276c.mp4"),
    "mother_samples":   (D_STORIES, "Mother_samples_everyones_food_a6da6444e0.mp4"),
    "mum_mishears":     (D_STORIES, "Mum_hears_word_misunderstands_c086c55630.mp4"),
    "auntie_wedding":   (D_STORIES, "Nigerian_auntie_runs_wedding_680e3613d9.mp4"),
    "landlord":         (D_STORIES, "Nigerian_landlord_appears_instantly_whenever_tenan_45463a3bd8.mp4"),
    "lagos_traffic":    (D_STORIES, "Overconfident_lagos_man_claims_he_can_beat_traffic_d71afd40c5.mp4"),
    "roommate_meal":    (D_STORIES, "Roommate_cooking_mysterious_meal_d5673d274d.mp4"),
    "boarding_sch":     (D_STORIES, "Strict_boarding_school_student_becomes_legend_for__0b1b93ac2e.mp4"),
    "tailor":           (D_STORIES, "Tailor_promises_outfit_by_tomorrow_0e885dd052.mp4"),
    "side_hustle":      (D_STORIES, "Three_friends_start_side_hustle_with_confidence_bu_5fa2687dbc.mp4"),
    "salon":            (D_STORIES, "Woman_enters_salon_social_event_095dc0e521.mp4"),
    "young_abroad":     (D_STORIES, "Young_man_returns_from_abroad_acting_like_local_fo_a20795ae2e.mp4"),

    # ── Africa Hero (b-roll) ──────────────────────────────────────────────────
    "h_market":         (D_HERO, "2_accra_market_202601130847_7htp0.mp4"),
    "h_nairobi":        (D_HERO, "4_nairobi_tech_202601130851_o6ceb.mp4"),
    "h_dakar":          (D_HERO, "5_dakar_flavour_202601130851_ncpzf.mp4"),
    "h_rwanda":         (D_HERO, "6_rwanda_calm_202601130851_t5djo.mp4"),
    "h_east":           (D_HERO, "7_east_african_202601130852_6sx7b.mp4"),
    "h_jollof":         (D_HERO, "11_jollof_war_202601130958_yrhjr.mp4"),
    "h_amapiano":       (D_HERO, "12_amapiano_night_202601130999_7dywt.mp4"),
    "h_matatu":         (D_HERO, "13_matatu_art_202601130959_b3j1r.mp4"),
    "h_capetown":       (D_HERO, "16_cape_town_202601131000_2izyu.mp4"),
    "h_auntie":         (D_HERO, "17_the_auntie_202601131000_ry0pu.mp4"),
    "h_braai":          (D_HERO, "18_braai_culture_202601131000_zt3ry.mp4"),
    "h_power":          (D_HERO, "30_the_power_202601131028_1del5.mp4"),
    "h_roundabout":     (D_HERO, "34_the_roundabout_202601131029_rm2wz.mp4"),
    "h_braids":         (D_HERO, "35_braids_take_202601131029_bbg0n.mp4"),
    "h_barbers":        (D_HERO, "39_street_barbers_202601131030_czyo1.mp4"),
    "h_lagos":          (D_HERO, "1_lagos_it_202601130847_r5ust.mp4"),

    # ── African Comedy (b-roll) ───────────────────────────────────────────────
    "c_church":         (D_COMEDY, "Comedy_sketch_a_ghanaian_church_congregation_in_ac_bac630d3bb.mp4"),
    "c_market":         (D_COMEDY, "Comedy_sketch_a_nigerian_market_seller_in_lagos_we_71af6c440d.mp4"),
    "c_matatu":         (D_COMEDY, "Overloaded_matatu_minibus_nairobi_260c92b2e9.mp4"),
    "c_goat_road":      (D_COMEDY, "Goat_causes_traffic_jam_c7b02bd577.mp4"),
    "c_goat_roof":      (D_COMEDY, "Goat_standing_on_roof_d5ee07aba7.mp4"),
    "c_auntie_chop":    (D_COMEDY, "Auntie_stops_man_eating_chop_bc582b7a74.mp4"),
    "c_bicycle":        (D_COMEDY, "A_rusty_old_bicycle_leaning_against_a_mud_wall_in__dc090f6d4b.mp4"),

    # ── African Food (b-roll) ─────────────────────────────────────────────────
    "f_jollof":         (D_FOOD, "A_steaming_pot_of_jollof_rice_cooking_on_an_open_f_9fd73188e5.mp4"),
    "f_table":          (D_FOOD, "African_food_table_celebration_aa5bf9d812.mp4"),
    "f_fufu_hands":     (D_FOOD, "Hands_pounding_fufu_mortar_pestle_352c31cf63.mp4"),
    "f_pepper_soup":    (D_FOOD, "Pepper_soup_with_goat_meat_60eef1ca23.mp4"),
    "f_suya":           (D_FOOD, "Suya_meat_skewers_sizzling_grill_79dfa0ab7d.mp4"),
    "f_plantains":      (D_FOOD, "Fried_plantains_cooking_in_oil_8644b5a9dd.mp4"),
    "f_egusi":          (D_FOOD, "Egusi_soup_with_assorted_meats_4e7d930139.mp4"),
    "f_pounded_yam":    (D_FOOD, "Pounded_yam_being_served_on_a_white_plate_next_to__42cc425c4a.mp4"),
    "f_akara":          (D_FOOD, "Akara_deepfried_in_pan_10ea190a89.mp4"),
    "f_woman_stirs":    (D_FOOD, "Ghanaian_woman_stirring_soup_50d6c7576e.mp4"),
    "f_braai":          (D_FOOD, "South_african_braai_meats_grill_e26e380a81.mp4"),
    "f_goat_meat":      (D_FOOD, "Goat_meat_sliced_by_butcher_f201907311.mp4"),

    # ── African Markets (b-roll) ──────────────────────────────────────────────
    "m_sunset":         (D_MARKETS, "African_marketplace_at_sunset_73f7be59f4.mp4"),
    "m_outdoor":        (D_MARKETS, "African_outdoor_market_activity_7b1edf0f40.mp4"),
    "m_fabrics":        (D_MARKETS, "African_wax_print_fabrics_market_f4fc1179a7.mp4"),
    "m_night":          (D_MARKETS, "Cinematic_wide_shot_of_an_african_night_market_lit_9be0d6c7b8.mp4"),
    "m_produce":        (D_MARKETS, "Fresh_produce_at_african_market_9189b6acc1.mp4"),
    "m_aerial":         (D_MARKETS, "Aerial_drone_shot_descending_market_c0a3ee2020.mp4"),
    "m_fish":           (D_MARKETS, "African_fish_market_with_fish_c449d23490.mp4"),
    "m_spices":         (D_MARKETS, "Closeup_shot_of_colorful_spice_stalls_in_a_north_a_c764155862.mp4"),
    "m_fabric_cloth":   (D_MARKETS, "Fabric_market_with_patterned_cloth_1df9eaaae2.mp4"),
    "m_dawn":           (D_MARKETS, "African_village_market_at_dawn_8007b7e579.mp4"),

    # ── Rural Africa (b-roll) ─────────────────────────────────────────────────
    "r_sunset":         (D_RURAL, "African_sunset_over_plains_91d080d4b9.mp4"),
    "r_elder":          (D_RURAL, "African_elder_woman_sitting_hut_34acebe34f.mp4"),
    "r_farmer":         (D_RURAL, "African_farmer_tilling_red_soil_ba60e5da79.mp4"),
    "r_children":       (D_RURAL, "African_children_running_down_road_0066789a1b.mp4"),
    "r_savanna":        (D_RURAL, "Aerial_drone_shot_savanna_trees_a08f1f257f.mp4"),
    "r_water_pot":      (D_RURAL, "African_woman_balancing_water_pot_b13085b09a.mp4"),
    "r_school":         (D_RURAL, "Children_walking_to_school_rural_1bed2343b3.mp4"),
}

# Fix the amapiano filename typo
CLIP_MAP["h_amapiano"] = (D_HERO, "12_amapiano_night_202601130959_7dywt.mp4")


# ── 50 Videos ─────────────────────────────────────────────────────────────────
VIDEOS: list[dict] = [

    # 01
    {
        "slug": "01-the-church-usher",
        "title": "The Church Usher",
        "scenes": [
            {"line": "In every African church, there is one person who was not appointed by God but has taken the role very seriously anyway.", "clip": "church_usher_a"},
            {"line": "The usher.", "clip": "c_church"},
            {"line": "Armed with a clipboard, a lanyard, and an expression that says: I am management.", "clip": "church_usher_a"},
            {"line": "You will sit where you are told. You will not sit where you are not told.", "clip": "c_church"},
            {"line": "He has memorised every seat in the building and which families sat where in 2017.", "clip": "church_usher_b"},
            {"line": "Someone sits in the wrong row. He appears immediately. Silently. Just there.", "clip": "church_usher_b"},
            {"line": "He will escort you to a different seat without making eye contact. Professionally.", "clip": "c_church"},
            {"line": "During worship, he is not worshipping. He is patrolling.", "clip": "church_usher_a"},
            {"line": "During the sermon, he monitors the exits. Nothing gets past him. Nothing.", "clip": "church_usher_b"},
            {"line": "The pastor thanks the ushers at the end. He nods once. He already knew.", "clip": "c_church"},
            {"line": "He goes home and reviews the seating plan for next Sunday. This is his calling.", "clip": "r_sunset"},
        ],
    },

    # 02
    {
        "slug": "02-grandmas-lie-detector",
        "title": "Grandma's Lie Detector",
        "scenes": [
            {"line": "African grandmothers do not need technology to detect a lie. They simply know.", "clip": "grandma_lies"},
            {"line": "Scientists have studied this. They call it: decades of not being fooled.", "clip": "r_elder"},
            {"line": "You come in late. She is already sitting in the chair. Facing the door. Waiting.", "clip": "grandma_lies"},
            {"line": "She doesn't ask where you were. She just looks at you. That's sufficient.", "clip": "r_elder"},
            {"line": "You begin your excuse. It involves traffic, a friend, and a very believable sequence of events.", "clip": "grandma_lies"},
            {"line": "She blinks once. Slowly. She has heard better lies from politicians.", "clip": "h_auntie"},
            {"line": "You add more details. The story becomes more elaborate. More confident.", "clip": "grandma_lies"},
            {"line": "She says: is that so. Not as a question. As a verdict.", "clip": "r_elder"},
            {"line": "You confess. The full truth. Immediately. You don't know why. She didn't even ask.", "clip": "grandma_lies"},
            {"line": "She nods. She knew before you came through the door.", "clip": "r_sunset"},
            {"line": "African grandmothers are not old. They are upgraded.", "clip": "grandma_lies"},
        ],
    },

    # 03
    {
        "slug": "03-the-mum-tax",
        "title": "The Mum Tax",
        "scenes": [
            {"line": "There is a universal tax that every African household pays. It is unavoidable. It is your mother.", "clip": "mum_food"},
            {"line": "You order food. She walks past. She picks up one piece. Then another. Then sits down.", "clip": "mum_food"},
            {"line": "This is not theft. This is her right. She carried you for nine months. The food is payment.", "clip": "mother_samples"},
            {"line": "She will taste your jollof and tell you what's missing. Then eat half of it while explaining.", "clip": "f_jollof"},
            {"line": "You cook for the whole family. She samples every pot before it reaches the table.", "clip": "mother_samples"},
            {"line": "Quality control, she calls it. Your plate arrives slightly smaller than everyone else's.", "clip": "f_table"},
            {"line": "You order takeaway specifically so there's no sharing. She opens the container immediately.", "clip": "mum_food"},
            {"line": "She tries one chip. Then another. She is now invested in the chips.", "clip": "mother_samples"},
            {"line": "You have accepted this. You now order extra portions as a buffer. A sacrificial portion.", "clip": "f_plantains"},
            {"line": "She finds the sacrificial portion suspicious. She samples from your actual plate instead.", "clip": "mum_food"},
            {"line": "The mum tax cannot be avoided. It can only be accommodated. Budget accordingly.", "clip": "r_sunset"},
        ],
    },

    # 04
    {
        "slug": "04-the-midnight-kitchen",
        "title": "The Midnight Kitchen",
        "scenes": [
            {"line": "There is a specific type of African roommate. You will recognise them by the smell at 2am.", "clip": "roommate_mid"},
            {"line": "It is midnight. You are asleep. Then from the kitchen: the sound of a pot.", "clip": "roommate_meal"},
            {"line": "Then garlic. Then something that might be crayfish. Then an entire spice cabinet.", "clip": "f_woman_stirs"},
            {"line": "You get up to investigate. You find him completely at peace, cooking a full three-course meal.", "clip": "roommate_mid"},
            {"line": "You ask what he's making. He explains a dish that takes four hours in a tone that implies this is normal.", "clip": "roommate_meal"},
            {"line": "He offers you some. You are confused. You are also slightly hungry. You accept.", "clip": "f_pepper_soup"},
            {"line": "It is extraordinary. The best thing you have eaten in weeks. At 2am. On a Tuesday.", "clip": "roommate_mid"},
            {"line": "You go back to bed. The kitchen looks like a crime scene.", "clip": "roommate_meal"},
            {"line": "In the morning, the dishes are done. He is asleep. Nothing is explained.", "clip": "f_table"},
            {"line": "This will happen again next week. You have learned to set an extra bowl.", "clip": "roommate_mid"},
            {"line": "The midnight cook is a mystery. The midnight cook is also an asset. Embrace him.", "clip": "r_sunset"},
        ],
    },

    # 05
    {
        "slug": "05-the-voice-note-weapon",
        "title": "The Voice Note Weapon",
        "scenes": [
            {"line": "The African auntie discovered voice notes and the world has not been the same since.", "clip": "auntie_voice"},
            {"line": "She does not type. She does not call. She sends voice notes. Many voice notes.", "clip": "h_auntie"},
            {"line": "The first one arrives at seven in the morning. It is four minutes and thirty seconds long.", "clip": "auntie_voice"},
            {"line": "It begins with a greeting, moves into general news, and arrives at the actual point at minute three.", "clip": "auntie_voice"},
            {"line": "You do not respond immediately. Three more voice notes arrive within the hour.", "clip": "h_auntie"},
            {"line": "The second voice note references the fact that you didn't respond to the first voice note.", "clip": "auntie_voice"},
            {"line": "The third voice note asks if you are well, because you seem different lately.", "clip": "h_auntie"},
            {"line": "The fourth voice note is the main topic she wanted to discuss in the first voice note.", "clip": "auntie_voice"},
            {"line": "You listen to all of them in one sitting, then call her. She sends another voice note.", "clip": "auntie_voice"},
            {"line": "The voice note says she cannot talk right now, but here is what she wanted to say.", "clip": "h_auntie"},
            {"line": "The auntie with voice notes is unstoppable. She has found her medium. It is all of them.", "clip": "r_sunset"},
        ],
    },

    # 06
    {
        "slug": "06-the-barbers-promise",
        "title": "The Barber's Promise",
        "scenes": [
            {"line": "There is a barber in every African neighbourhood who has promised a lot and delivered something.", "clip": "barber_celeb"},
            {"line": "You show him a picture. A celebrity. Clean lines, perfect fade, international quality.", "clip": "h_barbers"},
            {"line": "He studies the picture. He nods slowly. He has seen this haircut before. He can do this.", "clip": "barber_celeb"},
            {"line": "He says nothing else. He picks up the clippers. He begins with tremendous confidence.", "clip": "barber_disaster"},
            {"line": "Halfway through, you notice something. The angle is different from the photo. Quite different.", "clip": "barber_celeb"},
            {"line": "You say nothing. He says nothing. The clippers continue.", "clip": "barber_disaster"},
            {"line": "He finishes. He holds up the mirror. He is looking at you expectantly.", "clip": "h_barbers"},
            {"line": "You look at what has happened to your head. You say: yeah, nice one.", "clip": "barber_disaster"},
            {"line": "You pay. You tip. You put your hat on immediately when you get outside.", "clip": "barber_celeb"},
            {"line": "Your friends ask what happened. You say you tried something new. Voluntarily.", "clip": "h_barbers"},
            {"line": "You are back next month. He has no memory of the incident. Neither do you. Officially.", "clip": "barber_disaster"},
        ],
    },

    # 07
    {
        "slug": "07-city-girl-village-rules",
        "title": "City Girl, Village Rules",
        "scenes": [
            {"line": "She came from the city. She had never met a goat before. Not personally.", "clip": "city_gf"},
            {"line": "The village received her with warmth, fresh air, and a chicken that got too close.", "clip": "r_children"},
            {"line": "The toilet situation was explained. Her face said everything her voice did not.", "clip": "city_gf"},
            {"line": "Breakfast was served at five-thirty. She had not yet slept. This was not discussed.", "clip": "r_farmer"},
            {"line": "She was asked to help with cooking. She was shown the outdoor fire. She took a photograph.", "clip": "city_gf"},
            {"line": "The grandmother watched her with the mild curiosity of someone observing an exotic bird.", "clip": "r_elder"},
            {"line": "By day two, she had been adopted. The aunties gave her a village name.", "clip": "city_gf"},
            {"line": "By day three, she was helping pound yam. Not well. But she was committed.", "clip": "f_fufu_hands"},
            {"line": "The goat followed her everywhere. This was love. She did not initially agree.", "clip": "city_gf"},
            {"line": "She left on day four. She cried. The village cried. The goat ran after the car.", "clip": "r_sunset"},
            {"line": "She posts about it on Instagram. It gets twelve thousand likes. She is returning next month.", "clip": "city_gf"},
        ],
    },

    # 08
    {
        "slug": "08-the-dancer-takes-over",
        "title": "The Dancer Takes Over",
        "scenes": [
            {"line": "It was a casual gathering. Some chairs, some music, some people just standing around.", "clip": "dancer"},
            {"line": "Nobody planned for what was about to happen. Nobody could have planned for this.", "clip": "h_amapiano"},
            {"line": "He walked in. He assessed the room. He assessed the music. He assessed the space available.", "clip": "dancer"},
            {"line": "The song changed. Something in him changed with it. He began.", "clip": "h_amapiano"},
            {"line": "In the first ten seconds, the conversation stopped. People put their drinks down.", "clip": "dancer"},
            {"line": "By twenty seconds, a circle had formed. Nobody organised it. It simply happened.", "clip": "h_amapiano"},
            {"line": "By thirty seconds, his jacket was off. It was given to someone to hold. They held it reverently.", "clip": "dancer"},
            {"line": "The party was no longer a party. It was a one-man performance with a supportive audience.", "clip": "h_amapiano"},
            {"line": "People were filming. People were putting their phones down because films couldn't capture it.", "clip": "dancer"},
            {"line": "He finished. He straightened his collar. He accepted a drink. He said nothing.", "clip": "h_amapiano"},
            {"line": "The party resumed. But everyone knew. Something had happened here. Something significant.", "clip": "dancer"},
        ],
    },

    # 09
    {
        "slug": "09-fresh-off-the-plane",
        "title": "Fresh Off the Plane",
        "scenes": [
            {"line": "They went abroad for six months. They have returned with a new accent and strong opinions.", "clip": "cousin_abroad"},
            {"line": "The family is delighted to have them back. The family is also slightly nervous.", "clip": "h_auntie"},
            {"line": "At the dinner table, the local food is presented. They look at it politely. Too politely.", "clip": "cousin_abroad"},
            {"line": "They say: oh, interesting. Interesting is not what you say about egusi. Egusi is not interesting.", "clip": "f_egusi"},
            {"line": "They ask if there's something lighter. The grandmother blinks. Lighter.", "clip": "young_abroad"},
            {"line": "They explain that abroad, they mostly eat salads. The uncle puts down his fork.", "clip": "cousin_abroad"},
            {"line": "By day three, they are eating the local food with both hands and asking for seconds.", "clip": "f_table"},
            {"line": "By day five, they are in the kitchen asking how to make the soup.", "clip": "young_abroad"},
            {"line": "By day seven, they have forgotten the accent. It returns briefly when they call their foreign friends.", "clip": "cousin_abroad"},
            {"line": "They are trying very hard to be sophisticated. The pepper soup is winning.", "clip": "f_pepper_soup"},
            {"line": "Africa will reclaim you. It is patient. It has pepper soup. It will wait.", "clip": "r_sunset"},
        ],
    },

    # 10
    {
        "slug": "10-dads-diy",
        "title": "Dad's DIY Disaster",
        "scenes": [
            {"line": "At some point in every African home, Dad decides something needs fixing. This is the beginning.", "clip": "dad_repair"},
            {"line": "He does not call a professional. Professionals are for people who lack confidence.", "clip": "dad_repair"},
            {"line": "He begins with the easy bit. The easy bit is not easy. Complications are discovered.", "clip": "h_lagos"},
            {"line": "He calls someone. That someone refers him to someone else. Someone else cannot come until Thursday.", "clip": "dad_repair"},
            {"line": "He decides to continue alone. He needs a tool he doesn't have. He improvises.", "clip": "h_power"},
            {"line": "The improvisation creates a new problem. The new problem is bigger than the original problem.", "clip": "dad_repair"},
            {"line": "He tells no one. He covers it temporarily. He says it's nearly done.", "clip": "h_lagos"},
            {"line": "Three weeks later, the professional arrives. He looks at what Dad did. He says nothing for a while.", "clip": "dad_repair"},
            {"line": "The professional charges more because of the additional complications Dad introduced.", "clip": "h_power"},
            {"line": "Dad pays without complaint. Dad tells the story of the repair as if he was largely responsible for the solution.", "clip": "dad_repair"},
            {"line": "Next month, something else breaks. Dad is already rolling up his sleeves.", "clip": "c_bicycle"},
        ],
    },

    # 11
    {
        "slug": "11-the-driver-who-knows-better",
        "title": "The Driver Who Knows Better",
        "scenes": [
            {"line": "He has been driving in this city for twenty years. He does not need directions.", "clip": "driver_lost"},
            {"line": "He certainly does not need GPS. GPS is for tourists and people who do not know the city.", "clip": "father_no_gps"},
            {"line": "You offer to navigate. He waves your phone away. He knows a shortcut.", "clip": "driver_lost"},
            {"line": "The shortcut involves a road that may or may not still exist. It does not still exist.", "clip": "h_roundabout"},
            {"line": "He adjusts. He knows another way. This way is also not ideal. But it is familiar.", "clip": "father_no_gps"},
            {"line": "Forty-five minutes pass. You are near where you started. He is calm. He has a plan.", "clip": "driver_lost"},
            {"line": "You subtly open Google Maps. He notices. He says he was just about to turn that way anyway.", "clip": "h_roundabout"},
            {"line": "Following the map, you arrive in eight minutes. He says the traffic must have cleared.", "clip": "driver_lost"},
            {"line": "Next time, he says, he knows an even better route. No GPS needed.", "clip": "father_no_gps"},
            {"line": "You smile. You say great. You have already opened Google Maps.", "clip": "h_roundabout"},
            {"line": "The African driver who knows better never doesn't know better. This is his superpower.", "clip": "r_sunset"},
        ],
    },

    # 12
    {
        "slug": "12-generator-king",
        "title": "Generator King",
        "scenes": [
            {"line": "When the power goes out, most people panic. He simply walks to his generator. Slowly.", "clip": "gen_king"},
            {"line": "He is in no rush. The power is out for everyone. His generator means the power is out for everyone except him.", "clip": "h_power"},
            {"line": "He doesn't turn it on immediately. He lets the silence sit for a moment.", "clip": "gen_king"},
            {"line": "Neighbours appear at their windows. They look in the direction of his compound.", "clip": "h_power"},
            {"line": "He checks the fuel. He checks it again. He is thorough. He is deliberate.", "clip": "gen_king"},
            {"line": "He decides who gets an extension cable tonight. This decision is not made lightly.", "clip": "h_power"},
            {"line": "There are terms. There have always been terms. Tonight's terms involve a favour to be named later.", "clip": "gen_king"},
            {"line": "The generator starts. Light comes to his compound. He nods once.", "clip": "h_power"},
            {"line": "A child runs over to charge a phone. He is redirected. Phone charging is premium service.", "clip": "gen_king"},
            {"line": "At ten o'clock, he turns it off. Not because the fuel is done. To assert dominance.", "clip": "h_power"},
            {"line": "Tomorrow the power will come back. He will still turn on the generator. For the principle of it.", "clip": "r_sunset"},
        ],
    },

    # 13
    {
        "slug": "13-the-goat-in-the-room",
        "title": "The Goat in the Room",
        "scenes": [
            {"line": "The family meeting had been called for three o'clock. Everyone arrived. Including the goat.", "clip": "goat_meeting"},
            {"line": "Nobody invited the goat. The goat did not require an invitation.", "clip": "c_goat_roof"},
            {"line": "The matter under discussion was serious. Inheritance. Property. Long-standing disagreements.", "clip": "goat_meeting"},
            {"line": "The goat walked to the centre of the room and stood there. Contributing nothing. Missing nothing.", "clip": "c_goat_road"},
            {"line": "The eldest uncle tried to continue. The goat made a sound. The room paused.", "clip": "goat_meeting"},
            {"line": "Someone fetched a broom to remove it. The goat regarded the broom with mild contempt.", "clip": "c_goat_roof"},
            {"line": "The meeting resumed around the goat. Adjustments were made. Chairs were moved.", "clip": "goat_meeting"},
            {"line": "At one point, the goat appeared to be listening. An aunt pointed this out. Others agreed.", "clip": "c_goat_road"},
            {"line": "The goat left of its own accord exactly forty minutes later. The timing was impeccable.", "clip": "goat_meeting"},
            {"line": "The family reached a resolution shortly after. Some felt the goat had helped. Indirectly.", "clip": "r_sunset"},
            {"line": "The goat attended no follow-up meetings. Its involvement was complete. Its work was done.", "clip": "goat_meeting"},
        ],
    },

    # 14
    {
        "slug": "14-very-important-person",
        "title": "Very Important Person",
        "scenes": [
            {"line": "He has a lanyard with his photo on it. His title is three words long. He mentions it often.", "clip": "office_guy"},
            {"line": "His desk faces the door so he can be seen being busy when people walk past.", "clip": "h_nairobi"},
            {"line": "He walks quickly through the office. He is not going anywhere specific. He is performing urgency.", "clip": "office_guy"},
            {"line": "He carries a folder. The folder contains a single printed email from two weeks ago.", "clip": "h_nairobi"},
            {"line": "In meetings, he uses a pen to point at things. Nothing is pointed at. The pen is symbolic.", "clip": "office_guy"},
            {"line": "He arrives on time. He notes loudly, for the room, that he arrived on time.", "clip": "biz_words"},
            {"line": "He sends emails to himself to remind himself how productive he has been.", "clip": "h_nairobi"},
            {"line": "He has a very direct line to management. By which he means: he once held the lift for the director.", "clip": "office_guy"},
            {"line": "At lunch, he eats at his desk. Not because he is busy. So people think he is busy.", "clip": "h_nairobi"},
            {"line": "His end-of-year review is always: meets expectations. He tells people: exceeds expectations.", "clip": "office_guy"},
            {"line": "He is applying for a promotion. The application is four pages. He wrote it during office hours.", "clip": "r_sunset"},
        ],
    },

    # 15
    {
        "slug": "15-the-football-expert",
        "title": "The Football Expert",
        "scenes": [
            {"line": "Every African neighbourhood has one. The man who knows football better than anyone alive.", "clip": "football_expert"},
            {"line": "He knows formations, statistics, transfer windows, and what the coach should have done instead.", "clip": "h_lagos"},
            {"line": "Before every match, his prediction is delivered with complete confidence. Always wrong.", "clip": "football_expert"},
            {"line": "He predicted the wrong winner of four consecutive tournaments. He has not acknowledged this.", "clip": "h_nairobi"},
            {"line": "During the match, he explains every decision as it happens. Loudly. Continuously.", "clip": "football_expert"},
            {"line": "When his team scores, his analysis was correct. When they don't, the referee intervened.", "clip": "h_lagos"},
            {"line": "After a loss, he explains what would have happened if the coach had listened to him.", "clip": "football_expert"},
            {"line": "His record is not the point. His certainty is the point. He has never been less than certain.", "clip": "h_nairobi"},
            {"line": "Before the next match, he issues a new prediction. It is delivered with complete confidence.", "clip": "football_expert"},
            {"line": "It is also wrong. He is already explaining why, before the final whistle has blown.", "clip": "h_lagos"},
            {"line": "But when it does come true — once, every several years — you will hear about it forever.", "clip": "r_sunset"},
        ],
    },

    # 16
    {
        "slug": "16-dressed-to-impress",
        "title": "Dressed to Impress",
        "scenes": [
            {"line": "Meeting the in-laws requires the right outfit. He did not have the right outfit.", "clip": "borrow_clothes"},
            {"line": "His own wardrobe was reviewed and found insufficient for the occasion. By him.", "clip": "m_fabrics"},
            {"line": "He borrowed a shirt from his cousin. A nice shirt. A shirt with history and a particular fit.", "clip": "borrow_clothes"},
            {"line": "The shirt was ironed. The trousers were pressed. The shoes were borrowed from someone else.", "clip": "m_fabric_cloth"},
            {"line": "He arrived at the house looking excellent. He was genuinely excellent-looking.", "clip": "borrow_clothes"},
            {"line": "The in-laws were impressed. The father shook his hand with warmth. The mother brought extra food.", "clip": "m_outdoor"},
            {"line": "He accepted the compliments about his outfit graciously. He said thank you. He did not elaborate.", "clip": "borrow_clothes"},
            {"line": "During lunch, he remembered his cousin needed the shirt back by six.", "clip": "m_sunset"},
            {"line": "He ate carefully. Very carefully. No soup gestures. No enthusiastic cutting.", "clip": "f_table"},
            {"line": "He left at five-forty-five. He said he had another engagement. This was not untrue.", "clip": "borrow_clothes"},
            {"line": "The in-laws told their daughter: he dresses well. She said yes. She knows what he dresses with.", "clip": "r_sunset"},
        ],
    },

    # 17
    {
        "slug": "17-its-not-even-hot",
        "title": "It's Not Even Hot",
        "scenes": [
            {"line": "He ordered the spicy pepper soup. He was told it was very spicy. He said: I'll be fine.", "clip": "food_mild"},
            {"line": "The soup arrived. It was the colour of a serious decision.", "clip": "f_pepper_soup"},
            {"line": "He took his first spoonful. His eyes watered slightly. He blinked once. Very controlled.", "clip": "food_mild"},
            {"line": "He said: it's actually not that hot. His voice was slightly higher than usual.", "clip": "f_pepper_soup"},
            {"line": "He took a second spoonful. His forehead had opinions. He wiped them away discreetly.", "clip": "food_mild"},
            {"line": "He called for water. Casually. As someone who wasn't experiencing anything particular.", "clip": "f_woman_stirs"},
            {"line": "He drank the water. He said: I just prefer cold water generally. As a lifestyle choice.", "clip": "food_mild"},
            {"line": "A third spoonful. He paused. He contemplated the spoon. He returned it to the bowl.", "clip": "f_egusi"},
            {"line": "He said the soup was good but he wasn't very hungry today. He had eaten earlier.", "clip": "food_mild"},
            {"line": "He had not eaten earlier. He had been looking forward to this soup all day.", "clip": "f_table"},
            {"line": "He paid. He left. He bought plain rice from the shop next door. Quietly. Privately.", "clip": "food_mild"},
        ],
    },

    # 18
    {
        "slug": "18-the-gym-philosopher",
        "title": "The Gym Philosopher",
        "scenes": [
            {"line": "He joined the gym in January. By February, he had also joined a different philosophy of life.", "clip": "gym_man"},
            {"line": "The gym changed him. Not just physically. Intellectually. Spiritually. Entirely.", "clip": "r_savanna"},
            {"line": "He now wakes at five. He says things like: the body is a temple. He says this at breakfast.", "clip": "gym_man"},
            {"line": "He has opinions on protein. Detailed, passionate, unsolicited opinions on protein.", "clip": "h_nairobi"},
            {"line": "He asks you if you stretch. He is concerned that you don't stretch. He wants to show you how.", "clip": "gym_man"},
            {"line": "He has a water bottle that holds two litres. He carries it everywhere. He means for you to notice.", "clip": "r_savanna"},
            {"line": "He no longer eats bread. He mourns bread. He speaks of bread the way you speak of an old friend.", "clip": "gym_man"},
            {"line": "He has discovered cold showers. He would like you to know about cold showers.", "clip": "h_nairobi"},
            {"line": "He has lost four kilograms. He mentions this in situations where it is not relevant.", "clip": "gym_man"},
            {"line": "You have known him for eight years. You miss him. He is still there. But there is more of him now.", "clip": "r_savanna"},
            {"line": "In March, he misses two sessions. In April, he is back to his previous schedule. Of everything.", "clip": "r_sunset"},
        ],
    },

    # 19
    {
        "slug": "19-corporate-africa",
        "title": "Corporate Africa",
        "scenes": [
            {"line": "He went to a two-day business seminar. He came back with a new vocabulary.", "clip": "biz_words"},
            {"line": "He now circles back, touches base, and moves the needle. Constantly.", "clip": "h_nairobi"},
            {"line": "He asks if you have bandwidth. You say yes. He schedules a sync. You did not want a sync.", "clip": "biz_words"},
            {"line": "Everything is now synergistic. He used that word three times before lunch.", "clip": "office_guy"},
            {"line": "He sends emails that are professionally warm. They begin with: hope this finds you well.", "clip": "biz_words"},
            {"line": "It does not find you well. But you reply saying it does.", "clip": "h_nairobi"},
            {"line": "He wants to take things offline. Nothing was online. He would like to take it offline anyway.", "clip": "biz_words"},
            {"line": "He references KPIs in a conversation about where to eat lunch. You agree with him.", "clip": "office_guy"},
            {"line": "He is pivoting. He is always pivoting. You are not sure from what or to what. Neither is he.", "clip": "biz_words"},
            {"line": "He has a vision. The vision is: continue working here but with more terminology.", "clip": "h_nairobi"},
            {"line": "At end of year drinks, he says it's been a great journey. It was January to December. Same as always.", "clip": "r_sunset"},
        ],
    },

    # 20
    {
        "slug": "20-the-fufu-struggle",
        "title": "The Fufu Struggle",
        "scenes": [
            {"line": "He volunteered to pound the fufu. He said it with confidence. That confidence was misplaced.", "clip": "fufu_bad"},
            {"line": "Fufu pounding is a skill. It looks simple. It is not simple. He is discovering this now.", "clip": "f_fufu_hands"},
            {"line": "The first few strokes were fine. Controlled. Reasonable. The pestle was manageable.", "clip": "fufu_bad"},
            {"line": "Then the fufu began to fight back. It is an elastic material with strong opinions.", "clip": "fufu_chaos"},
            {"line": "The rhythm went wrong. He over-corrected. The fufu left the mortar briefly.", "clip": "f_fufu_hands"},
            {"line": "He retrieved it. He continued. His shirt was no longer entirely clean. He continued.", "clip": "fufu_chaos"},
            {"line": "The grandmother watched from the doorway. She said nothing. Her face said everything.", "clip": "r_elder"},
            {"line": "He pounded harder to compensate for the chaos. This created more chaos. A cycle began.", "clip": "fufu_bad"},
            {"line": "After twelve minutes, he produced something. It was technically fufu. It was uniquely textured.", "clip": "fufu_chaos"},
            {"line": "The family ate it politely. Nobody commented on the texture. The grandmother commented on the texture.", "clip": "f_pounded_yam"},
            {"line": "He sat down. He was tired. He had new respect for everyone who does this easily. Daily. Cheerfully.", "clip": "f_fufu_hands"},
        ],
    },

    # 21
    {
        "slug": "21-market-woman-vs-world",
        "title": "Market Woman vs The World",
        "scenes": [
            {"line": "She has been at this stall since before you were born. She has seen every type of customer.", "clip": "market_w1"},
            {"line": "She has classified them. There are twelve types. She has responses for each type.", "clip": "m_outdoor"},
            {"line": "You approach. She assesses you in approximately one second. She knows your budget.", "clip": "market_w2"},
            {"line": "You begin to haggle. She listens patiently. She has heard your opening offer before.", "clip": "market_w1"},
            {"line": "She counters. Her counter is confident and not particularly close to your number.", "clip": "m_aerial"},
            {"line": "You make your face sad. You explain about the economy. She agrees about the economy. She does not move.", "clip": "market_w2"},
            {"line": "You begin to walk away. She watches. She has seen this. She knows exactly how far you'll walk.", "clip": "market_w1"},
            {"line": "She calls you back at the precise moment. Not too soon. Not too late. She has a formula.", "clip": "m_outdoor"},
            {"line": "You negotiate for seven more minutes. You land somewhere. You both feel you won.", "clip": "market_w2"},
            {"line": "You thank her. She is already greeting the next customer. You have been processed.", "clip": "market_w1"},
            {"line": "She has done this fifty-eight times today. It is eleven-thirty in the morning.", "clip": "m_sunset"},
        ],
    },

    # 22
    {
        "slug": "22-the-meat-war",
        "title": "The Meat War",
        "scenes": [
            {"line": "The family meal was peaceful until the meat was served. It was always going to come to this.", "clip": "meat_war"},
            {"line": "There was enough meat. There was simply not enough of the right pieces of meat.", "clip": "f_goat_meat"},
            {"line": "The serving spoon hovered over the pot. The room was watching the serving spoon.", "clip": "meat_war"},
            {"line": "The first piece went to the eldest. This was accepted. The second piece was disputed.", "clip": "f_table"},
            {"line": "Uncle wanted the round piece. Auntie said she had specifically not had the round piece last time.", "clip": "meat_war"},
            {"line": "The round piece became the centre of an argument that involved events from three Christmases ago.", "clip": "f_goat_meat"},
            {"line": "Someone brought up the 2019 incident. The 2019 incident had nothing to do with meat.", "clip": "meat_war"},
            {"line": "The round piece sat in the pot, unclaimed, while the debate continued around it.", "clip": "f_table"},
            {"line": "Grandma reached in and took the round piece. She ate it without comment. The argument lost its centre.", "clip": "meat_war"},
            {"line": "Peace was restored. The other pieces were distributed without incident.", "clip": "f_pepper_soup"},
            {"line": "This happens at every family meal. The meat is always outnumbered by the opinions about the meat.", "clip": "r_sunset"},
        ],
    },

    # 23
    {
        "slug": "23-first-class-minibus",
        "title": "First Class Minibus",
        "scenes": [
            {"line": "The conductor hung out of the door and called your destination like it was a luxury destination.", "clip": "minibus"},
            {"line": "You boarded. The seat was shared with two and a half people. You took your portion.", "clip": "c_matatu"},
            {"line": "He collected fares with the efficiency of a banking professional. Change was managed optimally.", "clip": "minibus"},
            {"line": "The driver found lanes that did not appear on any official map of the city.", "clip": "h_roundabout"},
            {"line": "The conductor announced stops. Each stop was announced as if it were a notable destination.", "clip": "minibus"},
            {"line": "Next stop: somewhere you were not going. He said it with such enthusiasm you almost got off.", "clip": "h_matatu"},
            {"line": "A phone began playing music. Nobody objected. It became the official soundtrack of the journey.", "clip": "minibus"},
            {"line": "Three people got on at a stop. The mathematics of the available space became interesting.", "clip": "c_matatu"},
            {"line": "The conductor resolved the mathematics. He was confident in his solution. The seat agreed eventually.", "clip": "minibus"},
            {"line": "You arrived. You had not thought you would arrive this quickly. The route was unconventional.", "clip": "h_roundabout"},
            {"line": "You paid. You left. You will take this minibus again tomorrow. It is the fastest option and you know it.", "clip": "minibus"},
        ],
    },

    # 24
    {
        "slug": "24-mum-misunderstands",
        "title": "Mum Misunderstands Everything",
        "scenes": [
            {"line": "You said one word. She heard a different word. The conversation went a different direction entirely.", "clip": "mum_mishears"},
            {"line": "You said you were tired. She heard: I am seriously unwell and need medical attention.", "clip": "h_auntie"},
            {"line": "She began listing remedies. You said you just needed sleep. She listed more remedies.", "clip": "mum_mishears"},
            {"line": "You said you were going out. She heard: I am about to make a series of bad decisions.", "clip": "h_auntie"},
            {"line": "She called twice before you arrived. She called three more times while you were there.", "clip": "mum_mishears"},
            {"line": "You mentioned a new friend. She heard: I am in a serious relationship that I have hidden from you.", "clip": "h_auntie"},
            {"line": "She began asking questions about this friend's family, location, and long-term intentions.", "clip": "mum_mishears"},
            {"line": "You clarified. She accepted the clarification. She continued asking questions anyway.", "clip": "h_auntie"},
            {"line": "You said you might get a pet. She heard: I am lonely and this is something I need to discuss.", "clip": "mum_mishears"},
            {"line": "You now carefully choose every word when speaking to her. It doesn't help.", "clip": "h_auntie"},
            {"line": "She hears what she hears. Her interpretation has been right often enough that you cannot fully argue.", "clip": "r_sunset"},
        ],
    },

    # 25
    {
        "slug": "25-the-wedding-director",
        "title": "The Wedding Director",
        "scenes": [
            {"line": "The auntie arrived at the wedding venue three hours early. The venue was not yet open.", "clip": "auntie_wedding"},
            {"line": "She waited. She made notes. She already had improvements to suggest about the tablecloths.", "clip": "m_fabrics"},
            {"line": "When the coordinator arrived, they discussed the programme. The auntie had a revised programme.", "clip": "auntie_wedding"},
            {"line": "The revised programme was longer. It had more speeches. The auntie was in three of them.", "clip": "m_sunset"},
            {"line": "During the ceremony, she positioned herself strategically. Near the front. Near a microphone.", "clip": "auntie_wedding"},
            {"line": "She told the photographer where to stand. The photographer had done this for twelve years.", "clip": "h_auntie"},
            {"line": "She managed the spraying of money with the precision of someone who had practised spraying money.", "clip": "auntie_wedding"},
            {"line": "She taste-tested the food before service. She had notes. The chef received the notes.", "clip": "f_table"},
            {"line": "The couple thanked her in their speech. She stood up. She appeared to have prepared remarks.", "clip": "auntie_wedding"},
            {"line": "The remarks took eleven minutes. They included anecdotes, advice, and a brief life philosophy.", "clip": "h_auntie"},
            {"line": "The couple is married. The wedding was perfect. The auntie is already planning the first birthday.", "clip": "auntie_wedding"},
        ],
    },

    # 26
    {
        "slug": "26-the-landlord",
        "title": "The Landlord",
        "scenes": [
            {"line": "You have been in the apartment for three years. You see your landlord twice: rent day and whenever you have guests.", "clip": "landlord"},
            {"line": "The mechanism by which he detects guests is unknown. It has been studied. It remains unknown.", "clip": "h_lagos"},
            {"line": "He does not ring the bell. He appears at the gate. He has always just been passing.", "clip": "landlord"},
            {"line": "He would like to check the taps. He checks the taps at eleven on a Saturday.", "clip": "h_power"},
            {"line": "The taps are fine. They were fine last month when he also checked them. He nods. The taps are noted.", "clip": "landlord"},
            {"line": "Rent is due. He mentions this eleven days before it is due. He mentions it again seven days before.", "clip": "h_lagos"},
            {"line": "He has a list of things that need fixing. The list has been consistent since 2021.", "clip": "landlord"},
            {"line": "Nothing on the list has been fixed. The list has been reviewed many times. The reviewing is the action.", "clip": "h_power"},
            {"line": "He increased the rent. The reason was: general increases. He was not more specific than that.", "clip": "landlord"},
            {"line": "You asked about the broken window. He said he would look into it. He has looked into the window.", "clip": "h_lagos"},
            {"line": "The window remains broken. The rent has increased. You are saving for a deposit elsewhere. Quietly.", "clip": "r_sunset"},
        ],
    },

    # 27
    {
        "slug": "27-lagos-traffic-confidence",
        "title": "Lagos Traffic Confidence",
        "scenes": [
            {"line": "He said he could beat the traffic. He said this with complete certainty at eight in the morning.", "clip": "lagos_traffic"},
            {"line": "He knows Lagos. He has driven Lagos for fifteen years. Lagos has not changed his mind about this.", "clip": "h_roundabout"},
            {"line": "He left at the time that would beat the traffic. The traffic did not receive this plan.", "clip": "lagos_traffic"},
            {"line": "The traffic was already established when he arrived. It had been there for some time. It was comfortable.", "clip": "h_roundabout"},
            {"line": "He took the shortcut. The shortcut was also occupied. By traffic. Comprehensive traffic.", "clip": "lagos_traffic"},
            {"line": "He tried another route. He knows all the routes. The routes know him too. They were ready.", "clip": "h_matatu"},
            {"line": "He called ahead to say he was five minutes away. He was forty-five minutes away.", "clip": "lagos_traffic"},
            {"line": "He arrived. He was calm. He explained the traffic as if it was a new and unexpected development.", "clip": "h_roundabout"},
            {"line": "Tomorrow he will leave at the same time. He has identified what went wrong. The other drivers.", "clip": "lagos_traffic"},
            {"line": "He has a new shortcut. Nobody has used this shortcut. This is because it does not save time.", "clip": "h_roundabout"},
            {"line": "He believes in the shortcut. The shortcut has not earned this belief. He gives it anyway.", "clip": "r_sunset"},
        ],
    },

    # 28
    {
        "slug": "28-the-tailors-tomorrow",
        "title": "The Tailor's Tomorrow",
        "scenes": [
            {"line": "He said it would be ready by tomorrow. Tomorrow was three weeks ago.", "clip": "tailor"},
            {"line": "You called on the first tomorrow. He said: yes, come tomorrow. You came tomorrow.", "clip": "m_fabrics"},
            {"line": "The outfit was not ready. It had been started. Starting is something. He emphasised the starting.", "clip": "tailor"},
            {"line": "You called on the second tomorrow. He said he had been having some challenges. He would call you.", "clip": "m_fabric_cloth"},
            {"line": "He did not call. You called. He said: come tomorrow. There was warmth in his voice.", "clip": "tailor"},
            {"line": "On the fourth tomorrow, you visited in person. You saw the fabric. It recognised you.", "clip": "m_fabrics"},
            {"line": "He was working on another outfit. He said yours was almost done. You did not see yours.", "clip": "tailor"},
            {"line": "You set a firm date. You were specific about the date. You held the date in the air between you.", "clip": "m_fabric_cloth"},
            {"line": "He agreed to the date with conviction. He was sincere. He meant the date at the time.", "clip": "tailor"},
            {"line": "The outfit was not ready on that date. It was ready five days later and it was extraordinary.", "clip": "tailor"},
            {"line": "You went to collect it. You forgot to be angry. It was too good to be angry about.", "clip": "m_sunset"},
        ],
    },

    # 29
    {
        "slug": "29-side-hustle-season",
        "title": "Side Hustle Season",
        "scenes": [
            {"line": "They met on a Saturday morning with a business idea, three laptops, and unreasonable confidence.", "clip": "side_hustle"},
            {"line": "The idea was good. It had been had by others. They did not know this yet.", "clip": "h_nairobi"},
            {"line": "They divided responsibilities. Everyone chose the role they most wanted rather than the role most needed.", "clip": "side_hustle"},
            {"line": "The logo was agreed upon by day two. The logo was the only thing fully completed for some time.", "clip": "h_lagos"},
            {"line": "They had a launch date. The launch date was specific. Then it became a target. Then approximate.", "clip": "side_hustle"},
            {"line": "Someone suggested more research was needed. The research phase lasted six weeks.", "clip": "h_nairobi"},
            {"line": "The idea was pivoted twice. The logo was updated once. The enthusiasm remained constant.", "clip": "side_hustle"},
            {"line": "One member left to focus on another opportunity. He wished them well. Professionally.", "clip": "h_lagos"},
            {"line": "The two remaining members had a very productive meeting about next steps. Steps were identified.", "clip": "side_hustle"},
            {"line": "The business is still in the planning phase. The logo remains excellent. Progress is being made.", "clip": "h_nairobi"},
            {"line": "By next year, they will either launch or pivot to a better idea. Either way, the logo works for both.", "clip": "r_sunset"},
        ],
    },

    # 30
    {
        "slug": "30-the-salon-effect",
        "title": "The Salon Effect",
        "scenes": [
            {"line": "She came in for a trim. She was there for four hours. This was always how it was going to go.", "clip": "salon"},
            {"line": "The salon is not merely a place of hair. It is a place of information, opinion, and community.", "clip": "h_braids"},
            {"line": "She took a seat. The woman beside her had news. The news was shared immediately.", "clip": "salon"},
            {"line": "She responded with news of her own. Her news was received with appropriate engagement.", "clip": "h_braids"},
            {"line": "The hairdresser began and also joined the conversation. She had her own related news.", "clip": "salon"},
            {"line": "A woman under the dryer offered context. The context was valuable. It raised more questions.", "clip": "h_barbers"},
            {"line": "By hour two, positions had been established. By hour three, conclusions were being drawn.", "clip": "salon"},
            {"line": "The trim was completed. She did not leave. There was still outstanding discussion.", "clip": "h_braids"},
            {"line": "She stayed for the resolution. The resolution raised a new topic. She adjusted her coat.", "clip": "salon"},
            {"line": "She left at closing time. Her hair was immaculate. She was also fully updated on everything.", "clip": "h_barbers"},
            {"line": "She will return next month for another trim. The conversation will still be going. She knows this.", "clip": "r_sunset"},
        ],
    },

    # 31
    {
        "slug": "31-boarding-school-legend",
        "title": "Boarding School Legend",
        "scenes": [
            {"line": "Every boarding school has one student who exists differently from all the others.", "clip": "boarding_sch"},
            {"line": "He was not the cleverest. He was not the most athletic. He was something more specific.", "clip": "r_school"},
            {"line": "He was the one who knew things. How to get things. How to avoid things. How things worked.", "clip": "boarding_sch"},
            {"line": "Junior students sought his advice on matters ranging from exam strategy to the location of snacks.", "clip": "r_children"},
            {"line": "He had an arrangement with the kitchen. Nobody asked about the arrangement. Food appeared.", "clip": "boarding_sch"},
            {"line": "He knew which teachers were strict and which were strict about different things. This map was invaluable.", "clip": "r_school"},
            {"line": "He was never caught doing anything that could be specifically named. This was an achievement.", "clip": "boarding_sch"},
            {"line": "He helped people with problems. The help was genuine. The gratitude was remembered by both parties.", "clip": "r_children"},
            {"line": "At graduation, the headmaster called him reliable. He had kept the school's informal systems running.", "clip": "boarding_sch"},
            {"line": "He is now in business. His clients describe him as exceptionally well-networked.", "clip": "h_nairobi"},
            {"line": "The skills transfer perfectly. Boarding school was an MBA. He just didn't know it at the time.", "clip": "r_sunset"},
        ],
    },

    # 32
    {
        "slug": "32-the-roadtrip",
        "title": "The Roadtrip",
        "scenes": [
            {"line": "Four people. One car. Eight hours. Two of them had very different ideas about navigation.", "clip": "father_no_gps"},
            {"line": "Dad was driving. Dad knew the way. Dad has always known the way. The way was in him.", "clip": "driver_lost"},
            {"line": "The GPS was offered. It was declined. It was offered again. It was declined again, more firmly.", "clip": "father_no_gps"},
            {"line": "An hour in, the road became unfamiliar. Dad said this was the scenic route.", "clip": "driver_lost"},
            {"line": "The scenic route continued for forty minutes. The scenery was consistent. Fields.", "clip": "h_roundabout"},
            {"line": "Mum quietly opened her phone. She held it below the window. The GPS began whispering directions.", "clip": "father_no_gps"},
            {"line": "Dad made a turn. The turn was the same turn the GPS suggested. Dad had already planned this turn.", "clip": "driver_lost"},
            {"line": "The children in the back had been asleep since the first wrong turn. They were navigating by instinct.", "clip": "r_children"},
            {"line": "The GPS got them back on route. Dad said the GPS agreed with him. This was technically true.", "clip": "father_no_gps"},
            {"line": "They arrived two hours late. Dad said the traffic was unpredictable. The traffic was fine.", "clip": "driver_lost"},
            {"line": "They will take this trip again next year. The same driver. The same GPS offer. Same outcome.", "clip": "r_sunset"},
        ],
    },

    # 33
    {
        "slug": "33-fufu-championship",
        "title": "Fufu Championship",
        "scenes": [
            {"line": "He challenged someone else to a fufu-pounding competition. He should not have done this.", "clip": "fufu_bad"},
            {"line": "The challenge was issued at a family gathering, in front of everyone who matters.", "clip": "f_fufu_hands"},
            {"line": "His opponent was an aunt who has been pounding fufu since before he was a concept.", "clip": "fufu_chaos"},
            {"line": "The mortars were set up. The yam was prepared. A small crowd gathered with expectations.", "clip": "f_fufu_hands"},
            {"line": "The aunt began. Her rhythm was immediate, efficient, and somewhat terrifying to watch.", "clip": "f_pounded_yam"},
            {"line": "He began. His rhythm was present. His rhythm was his own. His fufu had a personality.", "clip": "fufu_bad"},
            {"line": "The aunt finished in four minutes. Her fufu was smooth, consistent, and professionally presented.", "clip": "f_fufu_hands"},
            {"line": "He continued for another six minutes. His fufu was done in the sense that he had stopped.", "clip": "fufu_chaos"},
            {"line": "Both products were presented to the grandmothers. The grandmothers evaluated in silence.", "clip": "r_elder"},
            {"line": "The result was announced diplomatically. His fufu was described as: showing real effort.", "clip": "fufu_bad"},
            {"line": "He accepted the result gracefully. He challenged her to a rematch immediately. She declined. She has a life.", "clip": "r_sunset"},
        ],
    },

    # 34
    {
        "slug": "34-the-inlaw-visit",
        "title": "The In-Law Visit",
        "scenes": [
            {"line": "The in-laws were coming to visit. Preparations began eight days in advance.", "clip": "borrow_clothes"},
            {"line": "The house was cleaned in a way it had never been cleaned before, and would not be again.", "clip": "city_gf"},
            {"line": "Items were arranged. Aesthetic decisions were made about items that had never required aesthetics before.", "clip": "m_fabrics"},
            {"line": "The right outfit was located. The right outfit was borrowed. The right shoes were borrowed from someone else.", "clip": "borrow_clothes"},
            {"line": "They arrived. The house looked extraordinary. Nobody mentioned they didn't know it could look like this.", "clip": "city_gf"},
            {"line": "The in-laws walked through every room. They said: very nice. This was the desired response.", "clip": "m_outdoor"},
            {"line": "Food was served. Too much food was served. The food quantity communicated serious intentions.", "clip": "f_table"},
            {"line": "Conversation covered: family, plans, the future, and some remarks about the neighbourhood.", "clip": "borrow_clothes"},
            {"line": "The father-in-law went to use the bathroom. He was in there for some time. This was concerning.", "clip": "city_gf"},
            {"line": "He emerged. He said: nice tiles. This was the highest compliment of the visit.", "clip": "m_sunset"},
            {"line": "They left. The house was immediately returned to its original state. The borrowed shoes were returned.", "clip": "r_sunset"},
        ],
    },

    # 35
    {
        "slug": "35-the-spice-debate",
        "title": "The Spice Debate",
        "scenes": [
            {"line": "He said the soup was mild. The soup was not mild. This became the defining argument of the evening.", "clip": "food_mild"},
            {"line": "She said she had added a moderate amount of pepper. She knows what moderate means.", "clip": "meat_war"},
            {"line": "He explained his tolerance for spice. He described it as: internationally high.", "clip": "food_mild"},
            {"line": "He took a larger spoonful to demonstrate. He blinked four times consecutively.", "clip": "f_pepper_soup"},
            {"line": "He said: yes, as I was saying, mild. His voice was unchanged except for the pitch.", "clip": "food_mild"},
            {"line": "She offered him water. He accepted the water as a preference, not a necessity.", "clip": "f_egusi"},
            {"line": "The other family members were eating the soup without comment. They had adapted.", "clip": "meat_war"},
            {"line": "His cousin reached for the scotch bonnet to add more pepper. He watched this happen.", "clip": "f_table"},
            {"line": "He could not now admit to finding the soup hot. He ate on. He ate with commitment.", "clip": "food_mild"},
            {"line": "By the end of the meal, he had drunk three glasses of water as a general lifestyle choice.", "clip": "f_pepper_soup"},
            {"line": "He said: good soup. She said: yes, quite mild today. They understood each other perfectly.", "clip": "r_sunset"},
        ],
    },

    # 36
    {
        "slug": "36-market-economics",
        "title": "Market Woman Economics",
        "scenes": [
            {"line": "She has no economics degree. She has something better: thirty years of this market.", "clip": "market_w1"},
            {"line": "She knows supply and demand. She applies it in real time, intuitively, before the textbooks catch up.", "clip": "m_outdoor"},
            {"line": "When tomatoes are abundant, she buys bulk and stores correctly. The price falls. She waits.", "clip": "market_w2"},
            {"line": "She knows every supplier. She knows their prices, their moods, and their negotiating styles.", "clip": "m_produce"},
            {"line": "She knows every customer. She knows what they'll pay, what they're pretending they'll pay, and the difference.", "clip": "market_w1"},
            {"line": "She extends credit to trusted customers. She tracks this without a ledger. It is in her head.", "clip": "m_aerial"},
            {"line": "She identifies the new customer. She calibrates her approach. She is thorough.", "clip": "market_w2"},
            {"line": "She has survived three currency crises, two recessions, and one vendor who sold inferior goods nearby.", "clip": "m_sunset"},
            {"line": "She funded her children's education from this stall. One is now a banker. He knows less about money than she does.", "clip": "market_w1"},
            {"line": "She arrives first in the morning. She leaves last in the evening. She has done this for decades.", "clip": "m_dawn"},
            {"line": "Her stall will be here when the economists are still modelling what she already knows.", "clip": "r_sunset"},
        ],
    },

    # 37
    {
        "slug": "37-church-discipline",
        "title": "Church Discipline",
        "scenes": [
            {"line": "The service began at nine. It was nine-fifteen before a significant proportion of the congregation arrived.", "clip": "church_usher_a"},
            {"line": "They arrived in stages. Each stage was welcomed. Some stages were welcomed more audibly than others.", "clip": "c_church"},
            {"line": "The usher tracked arrivals. He had a system. The system was efficient. It was also personal.", "clip": "church_usher_b"},
            {"line": "Latecomers were guided to specific seats. Front seats. Very visible, very specific front seats.", "clip": "church_usher_a"},
            {"line": "This was not punishment. This was logistics. The usher would like you to know it was logistics.", "clip": "c_church"},
            {"line": "During the sermon, a phone rang. A specific type of silence fell across the congregation.", "clip": "church_usher_b"},
            {"line": "The usher identified the phone owner. He made note. This note was informal but durable.", "clip": "church_usher_a"},
            {"line": "The pastor addressed the congregation with love. The usher surveyed it with duty.", "clip": "c_church"},
            {"line": "The service ran forty minutes longer than the schedule. Nobody left. This was not negotiable.", "clip": "church_usher_b"},
            {"line": "At the end, the usher positioned himself at the exit. He blessed people as they left. On his terms.", "clip": "church_usher_a"},
            {"line": "Next Sunday: same time, same seats, same usher. He will be there before you. He is always there before you.", "clip": "r_sunset"},
        ],
    },

    # 38
    {
        "slug": "38-the-abroad-expert",
        "title": "The Abroad Expert",
        "scenes": [
            {"line": "She returned from four months in Canada with strong opinions about everything here.", "clip": "cousin_abroad"},
            {"line": "He returned from six months in the UK with a new way of pronouncing certain words.", "clip": "young_abroad"},
            {"line": "They met at a family gathering and recognised each other immediately.", "clip": "h_market"},
            {"line": "She said: you know, back there, they do this differently. He said: exactly, and also this.", "clip": "cousin_abroad"},
            {"line": "They spent forty minutes comparing their abroad experiences to their current surroundings.", "clip": "young_abroad"},
            {"line": "The surroundings did not seem bothered by the comparison.", "clip": "h_market"},
            {"line": "At dinner, they both declined the local food initially. Then reconsidered. Then ate the most.", "clip": "cousin_abroad"},
            {"line": "By dessert, the accent had softened. By tea, she was speaking normally.", "clip": "young_abroad"},
            {"line": "He admitted the food was better here. She agreed. They agreed on several things they hadn't expected.", "clip": "f_table"},
            {"line": "The abroad experience had given them things. But so had here. They were beginning to sort this out.", "clip": "cousin_abroad"},
            {"line": "They exchanged numbers. They are having lunch next week. Here. Local food. Their idea.", "clip": "r_sunset"},
        ],
    },

    # 39
    {
        "slug": "39-family-meeting",
        "title": "The Family Meeting",
        "scenes": [
            {"line": "The family meeting was called for three important matters. Six additional matters were raised.", "clip": "goat_meeting"},
            {"line": "The grandmother sat at the head. Not because she said so. Because that is where she sat.", "clip": "grandma_lies"},
            {"line": "The first matter was addressed. It quickly connected to a second matter from 2014.", "clip": "goat_meeting"},
            {"line": "Someone said something that reminded someone else of something they had been waiting to say.", "clip": "grandma_lies"},
            {"line": "The goat appeared at the door. It assessed the meeting. It came in anyway.", "clip": "goat_meeting"},
            {"line": "The grandmother caught two people lying about the same incident from different angles.", "clip": "grandma_lies"},
            {"line": "She said nothing. She simply looked at each of them in sequence. The truth appeared on its own.", "clip": "r_elder"},
            {"line": "The goat sat in the corner. It appeared to be following proceedings. An uncle pointed this out.", "clip": "goat_meeting"},
            {"line": "The grandmother said: animals always know. The meeting considered this.", "clip": "grandma_lies"},
            {"line": "Decisions were reached. The goat was not officially consulted. Its presence was nonetheless noted in informal minutes.", "clip": "goat_meeting"},
            {"line": "The meeting adjourned. The grandmother already knew what next month's meeting would be about.", "clip": "r_sunset"},
        ],
    },

    # 40
    {
        "slug": "40-auntie-power",
        "title": "Auntie Power",
        "scenes": [
            {"line": "The auntie operates across all domains simultaneously. This is not a limitation. This is the design.", "clip": "auntie_voice"},
            {"line": "She manages voice notes, family events, opinions, and someone else's wedding, all before noon.", "clip": "auntie_wedding"},
            {"line": "Her voice note from seven-thirty contained three separate subjects and a request for a callback.", "clip": "auntie_voice"},
            {"line": "The wedding she is managing is not hers. She was not asked to manage it. She is managing it.", "clip": "auntie_wedding"},
            {"line": "The coordinator now goes through her. This was not planned. It was inevitable.", "clip": "h_auntie"},
            {"line": "She called you twice today. Both calls contained useful information you needed. She knew you needed it.", "clip": "auntie_voice"},
            {"line": "The caterer has been briefed. The DJ has been briefed. The bride has been briefed.", "clip": "auntie_wedding"},
            {"line": "You asked her how she does it. She did not understand the question. There is no doing it. It simply is.", "clip": "auntie_voice"},
            {"line": "The family runs smoother when she is involved. The family runs on her. This is not mentioned.", "clip": "auntie_wedding"},
            {"line": "When she eventually takes a day off, nobody knows what to do. She does not take days off.", "clip": "h_auntie"},
            {"line": "The auntie is a system. The auntie is infrastructure. The auntie is non-negotiable.", "clip": "r_sunset"},
        ],
    },

    # 41
    {
        "slug": "41-african-office-life",
        "title": "African Office Life",
        "scenes": [
            {"line": "Nine o'clock. The office is ready. By nine twenty-five, people have begun arriving.", "clip": "office_guy"},
            {"line": "The arrival process involves greetings. Substantial greetings. Greetings that are investments.", "clip": "biz_words"},
            {"line": "You cannot bypass the greetings. Bypassing the greetings is noted. It is discussed later.", "clip": "office_guy"},
            {"line": "By ten o'clock, the first meeting of the day is being scheduled to discuss scheduling the other meetings.", "clip": "h_nairobi"},
            {"line": "The man with the business vocabulary is circling back on something from last week.", "clip": "biz_words"},
            {"line": "Lunch is taken seriously. Lunch is not a desk meal. Lunch is a social and gastronomic commitment.", "clip": "f_table"},
            {"line": "The office manager knows everything. She has always known everything. She tells you selectively.", "clip": "office_guy"},
            {"line": "There is a meeting at three. The meeting could have been an email. The email could have been nothing.", "clip": "biz_words"},
            {"line": "At four-thirty, genuine productivity begins. This is well understood by everyone.", "clip": "h_nairobi"},
            {"line": "At five, most people are still there because they arrived at nine twenty-five and must balance it.", "clip": "office_guy"},
            {"line": "The office closes at six. People leave at six-fifteen, warmly, with promises for tomorrow.", "clip": "r_sunset"},
        ],
    },

    # 42
    {
        "slug": "42-dance-culture",
        "title": "Dance Culture",
        "scenes": [
            {"line": "You do not need a reason to dance in Africa. You need a reason to stop.", "clip": "dancer"},
            {"line": "The music started. He was already standing in the right position. He had been waiting.", "clip": "h_amapiano"},
            {"line": "African dance is not performance. It is communication. Something important is being said.", "clip": "dancer"},
            {"line": "The hips move first. Everything else responds. This is the correct order.", "clip": "h_amapiano"},
            {"line": "He moved through the crowd creating space and filling it simultaneously. Physics was consulted.", "clip": "dancer"},
            {"line": "A woman nearby was also dancing. She was not performing. She was having a conversation with the music.", "clip": "h_amapiano"},
            {"line": "The conversation between dancer and music went on. The crowd was the audience. Nobody asked them. They attended.", "clip": "dancer"},
            {"line": "A child attempted to copy. The child was approximately forty percent accurate. This was celebrated.", "clip": "r_children"},
            {"line": "The elder in the corner watched. His feet moved very slightly. A decade or two ago, he was that dancer.", "clip": "r_elder"},
            {"line": "The song ended. Another started. The same people did not stop. They renegotiated with the new song.", "clip": "h_amapiano"},
            {"line": "Dance here is not recreation. It is maintenance. Of something important that cannot be named but can be felt.", "clip": "r_sunset"},
        ],
    },

    # 43
    {
        "slug": "43-power-and-authority",
        "title": "Power and Authority",
        "scenes": [
            {"line": "In any African neighbourhood, there are at least two people who hold power. They know each other.", "clip": "gen_king"},
            {"line": "The generator man controls light. The landlord controls space. Together they control a great deal.", "clip": "landlord"},
            {"line": "The generator man turns on the generator at seven. This is a statement of availability.", "clip": "gen_king"},
            {"line": "The landlord walks past at seven-fifteen. He is just passing. He notes the generator is on.", "clip": "landlord"},
            {"line": "They have an arrangement. The arrangement is not spoken. It does not need to be spoken.", "clip": "gen_king"},
            {"line": "When the generator breaks, the landlord suddenly needs something fixed. Balance is maintained.", "clip": "landlord"},
            {"line": "Both men are polite. Both men are firm. Both men have been here longer than most of the tenants.", "clip": "gen_king"},
            {"line": "Newcomers learn the systems by observation. The systems are not written down anywhere.", "clip": "landlord"},
            {"line": "A new tenant tried to bypass both systems. He now has a thorough understanding of the systems.", "clip": "gen_king"},
            {"line": "The generator man and the landlord occasionally have tea together. The tea is cordial.", "clip": "landlord"},
            {"line": "The neighbourhood runs. How it runs is understood by those who live there. Fully understood.", "clip": "r_sunset"},
        ],
    },

    # 44
    {
        "slug": "44-the-hair-experience",
        "title": "The Hair Experience",
        "scenes": [
            {"line": "He sat in the chair. He had a picture. The picture was of someone with different hair. He believed in the picture.", "clip": "barber_disaster"},
            {"line": "Meanwhile, in the salon across town, she had also arrived with a picture and strong expectations.", "clip": "salon"},
            {"line": "The barber assessed the picture. He assessed the available hair. He made a series of private calculations.", "clip": "h_barbers"},
            {"line": "The hairdresser at the salon assessed the picture. She had done this particular style before. She was confident.", "clip": "h_braids"},
            {"line": "He emerged from the barber after forty minutes with something adjacent to what he requested.", "clip": "barber_disaster"},
            {"line": "She emerged from the salon after three hours with something that exceeded what she requested.", "clip": "salon"},
            {"line": "He and she ran into each other outside. She looked excellent. He was wearing his hat.", "clip": "h_barbers"},
            {"line": "She said: nice hat. He said: nice hair. Both statements were accurate in different ways.", "clip": "h_braids"},
            {"line": "He asked for the name of her hairdresser. She gave it. He filed it away for the future.", "clip": "barber_disaster"},
            {"line": "She asked if his barber was good. He said: developing. She accepted this diplomatically.", "clip": "salon"},
            {"line": "Hair is identity in Africa. It is biography. It is also sometimes a hat. It is always something.", "clip": "r_sunset"},
        ],
    },

    # 45
    {
        "slug": "45-from-school-to-office",
        "title": "From School to Office",
        "scenes": [
            {"line": "He navigated boarding school with intelligence, creativity, and a talent for informal systems.", "clip": "boarding_sch"},
            {"line": "He graduated. He joined a company. He discovered the company had informal systems of its own.", "clip": "office_guy"},
            {"line": "The transition was smooth. The skills transferred. Not the ones they tested for. The other ones.", "clip": "boarding_sch"},
            {"line": "He knew which people to know. He knew which meetings to attend and which to be informed about later.", "clip": "office_guy"},
            {"line": "He understood that the official process and the actual process were two different maps of the same place.", "clip": "h_nairobi"},
            {"line": "In school, the kitchen arrangement. In the office, the client relationship. Different ingredients. Same recipe.", "clip": "boarding_sch"},
            {"line": "His manager described him as: extremely well-adapted to the organisational culture.", "clip": "office_guy"},
            {"line": "He is. He was adapted at fourteen. He has been adapting ever since. He is very good at this.", "clip": "boarding_sch"},
            {"line": "He was promoted after eighteen months. He thanked his team. He meant it. He also knows who his team is.", "clip": "h_nairobi"},
            {"line": "The boarding school taught him the curriculum. The informal school taught him everything else.", "clip": "office_guy"},
            {"line": "He is now mentoring the new staff. He tells them: learn the systems. Both of them. All of them.", "clip": "r_sunset"},
        ],
    },

    # 46
    {
        "slug": "46-the-african-mother",
        "title": "The African Mother",
        "scenes": [
            {"line": "She heard one word and understood a different thing entirely. This is a consistent feature.", "clip": "mum_mishears"},
            {"line": "She has been sampling everyone's food since before sampling was a word for it.", "clip": "mum_food"},
            {"line": "She said she was just tasting. She tasted a third of the pot. She has calibrated this differently.", "clip": "mother_samples"},
            {"line": "You called to say you were tired. She called back four times with remedies, then came over.", "clip": "mum_mishears"},
            {"line": "She brought food. She brought more food than a tired person requires. She brought comprehensive food.", "clip": "mum_food"},
            {"line": "She sampled the food she had brought. For quality. The quality was confirmed. She ate some more.", "clip": "mother_samples"},
            {"line": "She stayed for two hours. She fixed three things you hadn't noticed were broken.", "clip": "mum_mishears"},
            {"line": "She left. She called from the car to check you had eaten. You said yes. She sent more food anyway.", "clip": "mum_food"},
            {"line": "She sent a voice note. The voice note contained supplementary advice about what you mentioned earlier.", "clip": "mum_mishears"},
            {"line": "You hadn't mentioned it in the way she described. But her version was also accurate. Somehow.", "clip": "mother_samples"},
            {"line": "The African mother operates on information the rest of us haven't received yet. She is always right on time.", "clip": "r_sunset"},
        ],
    },

    # 47
    {
        "slug": "47-sunday-predictions",
        "title": "Sunday Predictions",
        "scenes": [
            {"line": "Every Sunday, before the match, he issues his prediction. The prediction is always specific. Always wrong.", "clip": "football_expert"},
            {"line": "He predicted a three-nil win. It was one-all. He said the tactical situation changed after kick-off.", "clip": "h_lagos"},
            {"line": "He predicted the wrong scorer, the wrong formation, and the wrong referee. He got the date right.", "clip": "football_expert"},
            {"line": "His friends have started betting against his predictions. They are doing well financially.", "clip": "h_nairobi"},
            {"line": "He knows this. He does not know this is because of his predictions. He thinks they are lucky.", "clip": "football_expert"},
            {"line": "During the match, his analysis of what should happen is detailed and accurate. Unfortunately it's about the wrong game.", "clip": "h_lagos"},
            {"line": "When his team loses, he identifies the specific moment it went wrong. He is correct about this moment.", "clip": "football_expert"},
            {"line": "He is an excellent analyst of what just happened. He is a challenging predictor of what will happen.", "clip": "h_nairobi"},
            {"line": "His friends love him. They value his company. They also value his predictions. Commercially.", "clip": "football_expert"},
            {"line": "Next week he will make a new prediction. It will be delivered with complete confidence.", "clip": "h_lagos"},
            {"line": "It will be wrong in interesting and specific ways. He is consistent. You have to respect consistency.", "clip": "r_sunset"},
        ],
    },

    # 48
    {
        "slug": "48-the-transformation",
        "title": "The Transformation",
        "scenes": [
            {"line": "He joined the gym on the first of January. He has not missed a session. He has also not stopped talking about it.", "clip": "gym_man"},
            {"line": "The body was the first change. The philosophy was the second. The vocabulary was the third.", "clip": "r_savanna"},
            {"line": "He now uses words like discipline, intentional, and compound movements in casual conversation.", "clip": "gym_man"},
            {"line": "He sent you an article about cold therapy at six in the morning. You had not asked for this article.", "clip": "h_nairobi"},
            {"line": "He no longer eats white rice. He is very clear about this boundary. The rice knows.", "clip": "f_pounded_yam"},
            {"line": "He meal preps on Sunday. He photographs the meal prep. The photographs are shared.", "clip": "gym_man"},
            {"line": "He suggested you join him for a morning session. He said five-thirty would be perfect.", "clip": "r_savanna"},
            {"line": "You said yes, you'd think about it. You have thought about it. The answer is no.", "clip": "gym_man"},
            {"line": "His overall mood has improved significantly. He is more patient, more energetic, more everything.", "clip": "h_nairobi"},
            {"line": "He is also more evangelical about all of the above. This is the cost. You pay it for his happiness.", "clip": "gym_man"},
            {"line": "He is doing well. You are proud of him. You are also setting your phone to silent at six am.", "clip": "r_sunset"},
        ],
    },

    # 49
    {
        "slug": "49-hustle-stories",
        "title": "Hustle Stories",
        "scenes": [
            {"line": "Three people, a good idea, and the absolute conviction that this time it would work.", "clip": "side_hustle"},
            {"line": "The guy who overuses business words was the one with the deck. The deck was forty-two slides.", "clip": "biz_words"},
            {"line": "The deck covered the opportunity, the strategy, the competitive landscape, and an exit plan for 2027.", "clip": "side_hustle"},
            {"line": "Slide thirty-eight: the market is ready. Slide thirty-nine: the team is ready. Slide forty-two: funding needed.", "clip": "biz_words"},
            {"line": "The funding conversation went several ways. None of them were the direction of funding.", "clip": "side_hustle"},
            {"line": "He pivoted the language. He said: we're seeking strategic partnership aligned with our vision.", "clip": "biz_words"},
            {"line": "The uncle said: so you need money. He said: we're seeking strategic alignment. The uncle said: how much.", "clip": "side_hustle"},
            {"line": "The uncle invested. The uncle is now cc'd on every email. The uncle has started using the word synergy.", "clip": "biz_words"},
            {"line": "The business is moving. Slowly. Intentionally. The deck has been updated to fifty slides.", "clip": "side_hustle"},
            {"line": "Progress is happening in ways that are sometimes visible and sometimes deeply strategic.", "clip": "h_nairobi"},
            {"line": "They will make it. Or they'll pivot to something better. The uncle will be cc'd either way.", "clip": "r_sunset"},
        ],
    },

    # 50
    {
        "slug": "50-african-stories",
        "title": "African Stories",
        "scenes": [
            {"line": "The usher, the grandmother, the midnight cook, the barber, the auntie. These are African stories.", "clip": "church_usher_a"},
            {"line": "The man who knows football better than anyone. The man who cannot make fufu. The man who insists food isn't hot.", "clip": "football_expert"},
            {"line": "They are not extraordinary people. They are ordinary people doing extraordinary things with ordinary situations.", "clip": "goat_meeting"},
            {"line": "The market woman who has seen it all. The landlord who appears from nowhere. The driver who knows a shortcut.", "clip": "market_w1"},
            {"line": "The daughter who came back from abroad and ate three plates of jollof rice before unpacking.", "clip": "cousin_abroad"},
            {"line": "The tailor who will have it ready by tomorrow. He has always meant this. Tomorrow is a flexible concept.", "clip": "tailor"},
            {"line": "The dancer who transformed a casual gathering into something people will talk about for a long time.", "clip": "dancer"},
            {"line": "These are the stories of a billion people who get up every day and build something from whatever is available.", "clip": "h_market"},
            {"line": "With humour. With stubbornness. With deep, undocumented expertise in living.", "clip": "r_elder"},
            {"line": "Africa's greatest export is not a resource. It is a way of being in the world that makes everything survivable.", "clip": "r_savanna"},
            {"line": "These are African stories. There are more. There are always more.", "clip": "r_sunset"},
        ],
    },
]


# ── Helpers ───────────────────────────────────────────────────────────────────
def log(msg: str) -> None:
    print(msg, flush=True)


def ffprobe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True,
    )
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def run_cmd(cmd: list[str], label: str = "") -> None:
    if label:
        log(f"    [{label}]")
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        log(f"ERROR: {' '.join(cmd[:6])}")
        log(result.stderr.decode(errors="replace")[-3000:])
        sys.exit(1)


def clip_path(slug: str) -> Path:
    folder, filename = CLIP_MAP[slug]
    p = folder / filename
    if not p.exists():
        raise FileNotFoundError(f"Clip not found: {p}")
    return p


def apply_atempo(path: Path, speed: float) -> None:
    if abs(speed - 1.0) < 0.02:
        return
    filters, s = [], speed
    while s > 2.0:
        filters.append("atempo=2.0"); s /= 2.0
    while s < 0.5:
        filters.append("atempo=0.5"); s /= 0.5
    filters.append(f"atempo={s:.4f}")
    tmp = path.with_suffix(".tempo_tmp.mp3")
    run_cmd(["ffmpeg", "-y", "-i", str(path), "-filter:a", ",".join(filters), str(tmp)])
    tmp.replace(path)


def make_tts(client: OpenAI, text: str, out: Path) -> None:
    if out.exists():
        return
    log(f"      TTS: {text[:70]}...")
    out.parent.mkdir(parents=True, exist_ok=True)
    with client.audio.speech.with_streaming_response.create(
        model=TTS_MODEL,
        voice=TTS_VOICE,
        input=text,
        instructions=TTS_INSTRUCTIONS,
        response_format="mp3",
    ) as r:
        r.stream_to_file(out)
    if abs(SPEECH_SPEED - 1.0) > 0.02:
        apply_atempo(out, SPEECH_SPEED)


def trim_clip(src: Path, out: Path, duration: float, offset: float = 0.0) -> None:
    if out.exists():
        return
    clip_dur = ffprobe_duration(src)
    safe_offset = (offset % clip_dur) if clip_dur > 0 else 0.0
    vf = (
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={WIDTH}:{HEIGHT},setsar=1,fps={FPS}"
    )
    run_cmd([
        "ffmpeg", "-y",
        "-stream_loop", "-1",
        "-ss", f"{safe_offset:.3f}",
        "-i", str(src),
        "-t", f"{duration:.3f}",
        "-vf", vf,
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        str(out),
    ], label="trim")


def concat_files(parts: list[Path], out: Path, label: str = "concat") -> None:
    txt = out.parent / f"{out.stem}_{label}.txt"
    txt.write_text("\n".join(f"file '{p.resolve()}'" for p in parts), encoding="utf-8")
    run_cmd(["ffmpeg", "-y", "-f", "concat", "-safe", "0",
             "-i", str(txt), "-c", "copy", str(out)], label=label)


def srt_timestamp(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h = ms // 3_600_000; ms %= 3_600_000
    m = ms // 60_000;    ms %= 60_000
    s = ms // 1000;      ms %= 1000
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def write_srt(scenes_timed: list[dict], path: Path) -> None:
    lines = []
    for i, sc in enumerate(scenes_timed, 1):
        lines += [str(i), f"{srt_timestamp(sc['start'])} --> {srt_timestamp(sc['end'])}", sc["line"], ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def mux(video: Path, audio: Path, srt: Path | None, out: Path) -> None:
    cmd = ["ffmpeg", "-y", "-i", str(video), "-i", str(audio)]
    if srt and srt.exists():
        srt_esc = str(srt).replace("\\", "/").replace(":", "\\:")
        vf = (
            f"subtitles='{srt_esc}':"
            "force_style='FontName=Arial,FontSize=13,Bold=1,"
            "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
            "BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=60'"
        )
        cmd += ["-vf", vf]
    cmd += ["-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(out)]
    run_cmd(cmd, label="mux+subs")


# ── Build one video ───────────────────────────────────────────────────────────
def build_video(client: OpenAI, video: dict, idx: int, total: int) -> None:
    slug, title, scenes = video["slug"], video["title"], video["scenes"]

    log(f"\n{'='*62}")
    log(f"  [{idx+1}/{total}] {title}")
    log(f"{'='*62}")

    out_path = OUTPUT_DIR / f"{slug}.mp4"
    if out_path.exists():
        log(f"  Skipping (already done): {out_path.name}")
        return

    work_dir = TEMP_DIR / slug
    work_dir.mkdir(parents=True, exist_ok=True)

    # 1 ── TTS ────────────────────────────────────────────────────────────────
    log("  Generating TTS narration...")
    audio_paths: list[Path] = []
    for i, scene in enumerate(scenes):
        ap = work_dir / f"audio_{i:02}.mp3"
        make_tts(client, scene["line"], ap)
        audio_paths.append(ap)

    durations = [ffprobe_duration(p) for p in audio_paths]
    total_tts = sum(durations)
    gap = 0.4
    log(f"  TTS: {total_tts:.1f}s + {gap*len(scenes):.1f}s gaps = {total_tts+gap*len(scenes):.1f}s")

    # 2 ── Trim clips + pad audio ─────────────────────────────────────────────
    log("  Trimming clips...")
    video_segs, audio_segs = [], []
    clip_offsets: dict[str, float] = {}

    for i, (scene, dur) in enumerate(zip(scenes, durations)):
        cs = scene["clip"]
        src = clip_path(cs)
        offset = clip_offsets.get(cs, 0.0)
        seg_dur = dur + gap

        vseg = work_dir / f"vseg_{i:02}.mp4"
        trim_clip(src, vseg, seg_dur, offset)
        clip_offsets[cs] = offset + seg_dur
        video_segs.append(vseg)

        aseg = work_dir / f"aseg_{i:02}.mp3"
        if not aseg.exists():
            run_cmd([
                "ffmpeg", "-y",
                "-i", str(audio_paths[i]),
                "-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono",
                "-filter_complex",
                f"[1:a]atrim=duration={gap}[sil];[0:a][sil]concat=n=2:v=0:a=1[out]",
                "-map", "[out]", "-c:a", "libmp3lame", "-ar", "24000",
                str(aseg),
            ])
        audio_segs.append(aseg)

    # 3 ── Concat ──────────────────────────────────────────────────────────────
    log("  Concatenating...")
    raw_video = work_dir / "raw_video.mp4"
    raw_audio = work_dir / "raw_audio.mp3"
    concat_files(video_segs, raw_video, label="concat_v")
    concat_files(audio_segs, raw_audio, label="concat_a")

    # 4 ── SRT ─────────────────────────────────────────────────────────────────
    srt_path = work_dir / "subs.srt"
    t = 0.0
    scenes_timed = []
    for scene, dur in zip(scenes, durations):
        scenes_timed.append({"line": scene["line"], "start": t, "end": t + dur})
        t += dur + gap
    write_srt(scenes_timed, srt_path)

    # 5 ── Mux ─────────────────────────────────────────────────────────────────
    log("  Muxing + burning subtitles...")
    mux(raw_video, raw_audio, srt_path, out_path)

    dur = ffprobe_duration(out_path)
    size_mb = out_path.stat().st_size / 1024 / 1024
    log(f"  Done: {out_path.name}  ({dur:.1f}s, {size_mb:.1f} MB)")

    shutil.rmtree(work_dir, ignore_errors=True)


# ── Main ──────────────────────────────────────────────────────────────────────
def main() -> None:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY not set")

    client = OpenAI(api_key=api_key)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    log("=== Africa Stories Comedy — 50 × ~68s ===")
    log(f"Output: {OUTPUT_DIR}")
    log(f"Videos: {len(VIDEOS)}")

    for i, video in enumerate(VIDEOS):
        build_video(client, video, i, len(VIDEOS))

    log("\n=== ALL DONE ===")
    outputs = sorted(OUTPUT_DIR.glob("*.mp4"))
    total_size = sum(o.stat().st_size for o in outputs) / 1024 / 1024
    for o in outputs:
        dur = ffprobe_duration(o)
        size = o.stat().st_size / 1024 / 1024
        log(f"  {o.name}  {dur:.0f}s  {size:.1f}MB")
    log(f"\nTotal: {len(outputs)} videos, {total_size:.0f} MB")


if __name__ == "__main__":
    main()
