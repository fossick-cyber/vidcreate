#!/usr/bin/env python3
"""
africa_comedy.py

50 funny 60-second TikTok videos using Africa hero footage.
Written in West African Pidgin English. Sharp, street-smart humour.
Uses OpenAI TTS + ffmpeg. Outputs 1080x1920 (9:16) portrait.

Run: python3 africa_comedy.py
Env: OPENAI_API_KEY required. Reads /opt/vidcreate/env.sh if present.
Output: /opt/vidcreate/output/africa-comedy/
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

# ── Load env.sh ───────────────────────────────────────────────────────────────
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
CLIPS_DIR  = Path("/opt/vidcreate/input_videos/africa hero")
OUTPUT_DIR = Path("/opt/vidcreate/output/africa-comedy")
TEMP_DIR   = Path("/opt/vidcreate/temp/africa-comedy")

WIDTH, HEIGHT, FPS = 1080, 1920, 30
TTS_MODEL = "gpt-4o-mini-tts"
TTS_VOICE = "onyx"
TTS_INSTRUCTIONS = (
    "Fast, punchy Lagos street narrator. Nigerian Pidgin delivery. "
    "Sharp and quick — like a fast-talking radio DJ who has somewhere to be. "
    "Hit the punchlines hard and move on immediately. No lingering. No padding. "
    "Energetic, confident, slightly breathless pace throughout."
)
SPEECH_SPEED = 1.35  # atempo speed-up applied after TTS generation

# ── Clip registry ─────────────────────────────────────────────────────────────
CLIP_MAP: dict[str, str] = {
    "lagos_it":          "1_lagos_it_202601130847_r5ust.mp4",
    "accra_market":      "2_accra_market_202601130847_7htp0.mp4",
    "addis_ababa":       "3_addis_ababa_202601130851_ansdp.mp4",
    "nairobi_tech":      "4_nairobi_tech_202601130851_o6ceb.mp4",
    "dakar_flavour":     "5_dakar_flavour_202601130851_ncpzf.mp4",
    "rwanda_calm":       "6_rwanda_calm_202601130851_t5djo.mp4",
    "east_african":      "7_east_african_202601130852_6sx7b.mp4",
    "mozambique":        "8_mozambique_ocean_202601130856_jv7if.mp4",
    "time_is":           "9_time_is_202601130856_r1ed4.mp4",
    "africa_the":        "10_africa_the_202601130856_lfn3j.mp4",
    "jollof_war":        "11_jollof_war_202601130958_yrhjr.mp4",
    "amapiano":          "12_amapiano_night_202601130959_7dywt.mp4",
    "matatu":            "13_matatu_art_202601130959_b3j1r.mp4",
    "sahara":            "14_sahara_scale_202601130959_ipcwx.mp4",
    "this_is_15":        "15_this_is_202601130959_k4jok.mp4",
    "cape_town":         "16_cape_town_202601131000_2izyu.mp4",
    "auntie":            "17_the_auntie_202601131000_ry0pu.mp4",
    "braai":             "18_braai_culture_202601131000_zt3ry.mp4",
    "nile":              "19_nile__202601131000_arzpn.mp4",
    "africa_20":         "20_africa_the_202601131004_w5eli.mp4",
    "stop_calling":      "21_stop_calling_202601131004_vdj59.mp4",
    "this_is_22":        "22_this_is_202601131013_kwzxk.mp4",
    "the_hair":          "23_the_hair_202601131013_va38r.mp4",
    "one_minute":        "24_one_minute_202601131013_qquda.mp4",
    "this_is_25":        "25_this_is_202601131013_ux0wm.mp4",
    "if_youve":          "26_if_youve_202601131013_3bfes.mp4",
    "the_water":         "27_the_water_202601131014_7ihux.mp4",
    "this_is_28":        "28_this_is_202601131014_gxvog.mp4",
    "africas_real":      "29_africas_real_202601131014_kumwy.mp4",
    "the_power":         "30_the_power_202601131028_1del5.mp4",
    "sachet_water":      "32_sachet_water_202601131028_me65n.mp4",
    "roundabout":        "34_the_roundabout_202601131029_rm2wz.mp4",
    "braids":            "35_braids_take_202601131029_bbg0n.mp4",
    "call_response":     "37_the_callandresponse_202601131029_hwkh1.mp4",
    "street_barbers":    "39_street_barbers_202601131030_czyo1.mp4",
    "this_is_40":        "40_this_is_202601131032_63ydb.mp4",
}

S = CLIP_MAP.keys()  # just for reference

# ── 50 Video definitions ──────────────────────────────────────────────────────
# Each scene: {"line": pidgin narration, "clip": clip_slug}
VIDEOS: list[dict] = [

    # 01
    {
        "slug": "01-jollof-war",
        "title": "The Jollof War",
        "scenes": [
            {"line": "Make we talk about the most important war wey ever happen for dis earth.", "clip": "jollof_war"},
            {"line": "No guns. No border. Just rice. Jollof rice.", "clip": "accra_market"},
            {"line": "Nigeria say dem invent am. Ghana say dem perfect am. Both of dem dey lie.", "clip": "jollof_war"},
            {"line": "Senegal just dey look both of dem with pity, because Thieboudienne already won.", "clip": "dakar_flavour"},
            {"line": "The United Nations get no power here. Zero jurisdiction.", "clip": "jollof_war"},
            {"line": "Scientists don study dis matter. Dem call am: seasoning-based geopolitics.", "clip": "accra_market"},
            {"line": "No winner dey. Only flavour. And the flavour never die.", "clip": "dakar_flavour"},
        ],
    },

    # 02
    {
        "slug": "02-african-auntie",
        "title": "The African Auntie",
        "scenes": [
            {"line": "Nothing for this world get power like African auntie. Nothing.", "clip": "auntie"},
            {"line": "She know everything. She see everything. She remember dat thing you do for 2009.", "clip": "auntie"},
            {"line": "She go call you seventeen times, then ask why you no pick up.", "clip": "stop_calling"},
            {"line": "She go feed you until you cannot move. This na love. Receive am.", "clip": "auntie"},
            {"line": "She get opinion about your weight, your job, your girlfriend, and your handwriting.", "clip": "stop_calling"},
            {"line": "She always right. Even when she wrong. Especially when she wrong.", "clip": "auntie"},
            {"line": "One day you go understand. Today no be that day. Chop something first.", "clip": "stop_calling"},
        ],
    },

    # 03
    {
        "slug": "03-african-time",
        "title": "African Time: Documentary",
        "scenes": [
            {"line": "For Africa, time na concept. Not appointment.", "clip": "time_is"},
            {"line": "When person tell you dem dey five minutes away...", "clip": "one_minute"},
            {"line": "...dem still dey house. Looking for their key. And their shoe.", "clip": "roundabout"},
            {"line": "Event start time na seven. Real start time? Nine forty-five. If dem lucky.", "clip": "time_is"},
            {"line": "This no be disorganisation. Na different relationship with the universe.", "clip": "one_minute"},
            {"line": "One minute for here fit stretch to four hours. E don happen to all of us.", "clip": "roundabout"},
            {"line": "Africa dey run on African time. And e dey work, abeg.", "clip": "time_is"},
        ],
    },

    # 04
    {
        "slug": "04-street-barbers",
        "title": "The Street Barber",
        "scenes": [
            {"line": "The African street barber na artist. Na therapist. Na philosopher with clippers.", "clip": "street_barbers"},
            {"line": "No portfolio. No booking app. Only reputation and confidence. Plenty confidence.", "clip": "street_barbers"},
            {"line": "You siddon. You describe wetin you want. Him deliver something better than wetin you describe.", "clip": "the_hair"},
            {"line": "Him go also tell you wetin wrong with your government, your team, and your life choices.", "clip": "street_barbers"},
            {"line": "The braid ladies operate on different schedule. Siddon for ten. Stand up on Thursday.", "clip": "braids"},
            {"line": "E cost more than you expect. You pay without argument. Because you beautiful now.", "clip": "the_hair"},
            {"line": "Na priceless dis one. Carry your fine head go.", "clip": "braids"},
        ],
    },

    # 05
    {
        "slug": "05-matatu-chronicles",
        "title": "The Matatu Chronicles",
        "scenes": [
            {"line": "The matatu na Kenya's contribution to world art. And world terror.", "clip": "matatu"},
            {"line": "Part bus. Part nightclub. Part religious experience you never ask for.", "clip": "matatu"},
            {"line": "The conductor go hang outside door at full speed and calmly ask if you need change.", "clip": "roundabout"},
            {"line": "The speaker dem set louder than your thoughts, your worry, and your common sense.", "clip": "matatu"},
            {"line": "Speed limit na suggestion for here. E dey politely ignored every time.", "clip": "roundabout"},
            {"line": "You go reach your destination feeling spiritually transformed. Or traumatised. Same thing.", "clip": "nairobi_tech"},
            {"line": "Karibu Kenya. Please hold something.", "clip": "roundabout"},
        ],
    },

    # 06
    {
        "slug": "06-sachet-water",
        "title": "Sachet Water Supremacy",
        "scenes": [
            {"line": "The sachet. Thirty pesewas. No branding. No celebrity. No nonsense.", "clip": "sachet_water"},
            {"line": "Just pure, cold, perfect water inside small plastic bag. Na magic be dis.", "clip": "the_water"},
            {"line": "You bite the corner. You drink. You become one with the universe temporarily.", "clip": "sachet_water"},
            {"line": "Bottled water company spend billions on marketing. The sachet spend zero.", "clip": "accra_market"},
            {"line": "The sachet no need nothing. E just exist. Perfectly. Quietly. Winning.", "clip": "sachet_water"},
            {"line": "Tourists no understand. That na fine. More sachet for us.", "clip": "the_water"},
            {"line": "Welcome to West Africa. Here is pure water. You are welcome.", "clip": "accra_market"},
        ],
    },

    # 07
    {
        "slug": "07-amapiano-friday",
        "title": "Amapiano Friday",
        "scenes": [
            {"line": "Friday night for Cape Town. Braai don light. Log drum don call.", "clip": "amapiano"},
            {"line": "Amapiano no be invented. E was discovered. E was always inside all of us.", "clip": "amapiano"},
            {"line": "You fit be completely sober and still feel dis music for your knees. True talk.", "clip": "cape_town"},
            {"line": "The meat no ready yet. The music no stop. These na the only two rules.", "clip": "braai"},
            {"line": "Somebody's uncle dey dance right now in a way that defy human anatomy.", "clip": "amapiano"},
            {"line": "Nobody go home when dem say dem go go. Nobody ever do.", "clip": "cape_town"},
            {"line": "This na South Africa on Friday. This na the real GDP.", "clip": "braai"},
        ],
    },

    # 08
    {
        "slug": "08-silicon-savanna",
        "title": "Silicon Savanna",
        "scenes": [
            {"line": "Dem say Africa no get tech industry. Dem say dis with their mouth.", "clip": "nairobi_tech"},
            {"line": "Nairobi say: hold my M-Pesa. Give me one second.", "clip": "nairobi_tech"},
            {"line": "Lagos say: let me raise fifty million dollars first. I go come back.", "clip": "lagos_it"},
            {"line": "Kigali no talk anything. Dem too busy building the fastest internet on the continent.", "clip": "rwanda_calm"},
            {"line": "The Silicon Savanna no be metaphor. Na flex. Continent-sized flex.", "clip": "lagos_it"},
            {"line": "Your startup get free snacks and ping pong table. Very nice. Very nice.", "clip": "nairobi_tech"},
            {"line": "Ours get forty million customers and different continent. We dey fine.", "clip": "rwanda_calm"},
        ],
    },

    # 09
    {
        "slug": "09-call-and-response",
        "title": "Call and Response",
        "scenes": [
            {"line": "Africa don know one thing wey the rest of the world still dey learn.", "clip": "call_response"},
            {"line": "Everything na conversation. Every single thing.", "clip": "east_african"},
            {"line": "The market na conversation. The music na conversation. Even the traffic na negotiation.", "clip": "accra_market"},
            {"line": "The preacher call. The congregation respond. Nobody dey passive for this church.", "clip": "call_response"},
            {"line": "The drummer call. The dancer respond. The crowd no fit help but join.", "clip": "east_african"},
            {"line": "Even the roundabout na dialogue. Aggressive dialogue, but dialogue.", "clip": "roundabout"},
            {"line": "This no be chaos. This na jazz. This na Africa dey talk to herself.", "clip": "call_response"},
        ],
    },

    # 10
    {
        "slug": "10-africa-actually",
        "title": "Africa, Actually",
        "scenes": [
            {"line": "Africa no be country. Make we begin from there.", "clip": "africa_the"},
            {"line": "Fifty-four countries. Three thousand languages. Every climate wey exist.", "clip": "sahara"},
            {"line": "Sahara for north. Rainforest for middle. Perfect coastline absolutely everywhere.", "clip": "mozambique"},
            {"line": "The Nile don dey flow for millions of years. Nobody fully agree where e start. E dey fine.", "clip": "nile"},
            {"line": "E contain everything. Every flavour. Every rhythm. Every landscape ever imagined.", "clip": "africas_real"},
            {"line": "Every time the world count Africa out, Africa post continent-sized comeback.", "clip": "africa_20"},
            {"line": "This na Africa. Already home. No need your approval. Never need am.", "clip": "africas_real"},
        ],
    },

    # 11
    {
        "slug": "11-nepa-don-take-light",
        "title": "NEPA Don Take Light",
        "scenes": [
            {"line": "You dey watch final match. You dey charge your phone. Life dey sweet.", "clip": "the_power"},
            {"line": "Then NEPA take light.", "clip": "the_power"},
            {"line": "The darkness come fast. Like betrayal. Like the electricity board personally hate you.", "clip": "this_is_22"},
            {"line": "Generator owner for compound don become the most important man in the neighbourhood.", "clip": "lagos_it"},
            {"line": "You go hear am start from three houses away. The sound of salvation.", "clip": "the_power"},
            {"line": "You charge everything. Phone, laptop, your soul. Before dem take light again.", "clip": "this_is_22"},
            {"line": "NEPA. Never Expect Power Always. But we love dis country sha.", "clip": "the_power"},
        ],
    },

    # 12
    {
        "slug": "12-danfo-driver",
        "title": "The Danfo Driver",
        "scenes": [
            {"line": "The danfo driver get his own rules. Different from law. Different from physics.", "clip": "roundabout"},
            {"line": "He go create lane where lane no exist. He is the lane now.", "clip": "matatu"},
            {"line": "The conductor go shout your destination like it is personal attack on the street.", "clip": "matatu"},
            {"line": "Change? Dem no do change for here. You should have planned better, oga.", "clip": "roundabout"},
            {"line": "The bus go stop anywhere. Traffic light na suggestion. U-turn na always option.", "clip": "matatu"},
            {"line": "Inside this bus, nine people dey where five should dey. This na Africa physics.", "clip": "roundabout"},
            {"line": "Lagos go Lagos. E never finish. Oya, comot for road.", "clip": "lagos_it"},
        ],
    },

    # 13
    {
        "slug": "13-african-parents",
        "title": "African Parents",
        "scenes": [
            {"line": "African parents dey raise you with love, discipline, and confusing silence.", "clip": "auntie"},
            {"line": "You bring B in exam. Them ask: where the A go?", "clip": "stop_calling"},
            {"line": "You bring A. Them ask: why no be A plus? You think school na joke?", "clip": "auntie"},
            {"line": "The belt dey always somewhere. You no know where. That uncertainty na the punishment.", "clip": "stop_calling"},
            {"line": "Doctor, lawyer, or engineer. These na the three acceptable careers. The rest na hobby.", "clip": "auntie"},
            {"line": "But dem go show up for your graduation and cry. Every single parent. Every time.", "clip": "this_is_15"},
            {"line": "African parents no dey perfect. But dem dey try well well. We see you.", "clip": "auntie"},
        ],
    },

    # 14
    {
        "slug": "14-pepper-soup-night",
        "title": "Pepper Soup Night",
        "scenes": [
            {"line": "You get headache. You dey sick. You dey cold. There na one solution.", "clip": "accra_market"},
            {"line": "Pepper soup. Hot pepper soup wey make your nose run immediately.", "clip": "dakar_flavour"},
            {"line": "This no be food. This na medicine. Traditional medicine wey taste better than any tablet.", "clip": "accra_market"},
            {"line": "Your mama go bring am. You go sweat. You go cry small. Then you go feel better.", "clip": "auntie"},
            {"line": "Goat meat pepper soup specifically na West African penicillin. This na fact.", "clip": "dakar_flavour"},
            {"line": "Hospital dey. But pepper soup dey first.", "clip": "accra_market"},
            {"line": "Trust the process. Trust the pepper. Trust your mama.", "clip": "auntie"},
        ],
    },

    # 15
    {
        "slug": "15-owambe-party",
        "title": "Owambe Season",
        "scenes": [
            {"line": "Owambe. Yoruba word. English translation: controlled chaos with very good food.", "clip": "call_response"},
            {"line": "The invitation say twelve. Real start time na four. But the food go ready at seven.", "clip": "time_is"},
            {"line": "The aso-ebi fabric go cost you. But you must match. To not match na social crime.", "clip": "the_hair"},
            {"line": "The DJ go play one song for thirty minutes because nobody want am to stop.", "clip": "amapiano"},
            {"line": "Aunties go spray money on the couple like them dey water plant. This na blessing.", "clip": "auntie"},
            {"line": "Small chops go circulate. You go eat more than you plan. Every time. Without fail.", "clip": "accra_market"},
            {"line": "Owambe no end. E just move to the next venue. Welcome to Nigerian weekends.", "clip": "call_response"},
        ],
    },

    # 16
    {
        "slug": "16-okada-nation",
        "title": "Okada Nation",
        "scenes": [
            {"line": "When traffic go mad, when time short, there na only one solution.", "clip": "roundabout"},
            {"line": "Okada. The motorcycle taxi wey fear nothing and know every shortcut.", "clip": "matatu"},
            {"line": "You siddon behind. You hold on. Your life na now in the hands of a stranger.", "clip": "roundabout"},
            {"line": "Him go cut through gap wey bicycle fit barely pass. You go close your eyes.", "clip": "matatu"},
            {"line": "He will deliver you. Maybe not where you ask, but somewhere close enough.", "clip": "roundabout"},
            {"line": "The fare na negotiation. Everything for Africa na negotiation.", "clip": "accra_market"},
            {"line": "You reach. You alive. You pay. You thank God. Na so e go.", "clip": "matatu"},
        ],
    },

    # 17
    {
        "slug": "17-market-haggling",
        "title": "Market Haggling",
        "scenes": [
            {"line": "The first price wey dem give you for African market na fiction. Beautiful fiction.", "clip": "accra_market"},
            {"line": "The seller know. You know. Everybody know. But the dance must happen.", "clip": "accra_market"},
            {"line": "You look the item with sadness. Like am disappoint you. This na tactic.", "clip": "dakar_flavour"},
            {"line": "You offer half. Dem act wounded. You start to walk away slowly.", "clip": "accra_market"},
            {"line": "Dem call you back. You try not to smile. You turn around with serious face.", "clip": "dakar_flavour"},
            {"line": "You settle for somewhere between. Both of you feel like you win. This na the point.", "clip": "accra_market"},
            {"line": "No haggle, no buy. This na culture. This na sport. This na life.", "clip": "dakar_flavour"},
        ],
    },

    # 18
    {
        "slug": "18-football-sunday",
        "title": "Football Sunday in Africa",
        "scenes": [
            {"line": "Sunday morning. Church. Sunday afternoon. Football. This na the African schedule.", "clip": "this_is_15"},
            {"line": "The match start. Every man become tactical analyst immediately.", "clip": "lagos_it"},
            {"line": "The referee make one decision. Twenty-seven people explain why he is wrong simultaneously.", "clip": "call_response"},
            {"line": "The goalkeeper miss save. Somebody go accuse am of juju. Every time.", "clip": "nairobi_tech"},
            {"line": "Your team score. The whole compound hear. The whole street hear. The whole area hear.", "clip": "call_response"},
            {"line": "Your team lose. Silence. Painful, total, devastating silence.", "clip": "lagos_it"},
            {"line": "Next Sunday, same place, same passion, same insults to the referee. We no learn.", "clip": "this_is_15"},
        ],
    },

    # 19
    {
        "slug": "19-the-generator",
        "title": "The Generator",
        "scenes": [
            {"line": "In Africa, the man wey get generator for compound get special power.", "clip": "the_power"},
            {"line": "Not electricity. Social power. Political power. Neighbour power.", "clip": "lagos_it"},
            {"line": "Him go decide who get socket. Who get extension. Who get included or excluded.", "clip": "the_power"},
            {"line": "Generator fuel na currency. You bring fuel, you get light. This na the exchange.", "clip": "this_is_22"},
            {"line": "The generator go off at eleven. Not because fuel finish. To assert authority.", "clip": "the_power"},
            {"line": "Generator mechanic na the most powerful man in the neighbourhood. Fear him.", "clip": "lagos_it"},
            {"line": "One day we go get steady light. Until then, abeg, bring fuel.", "clip": "the_power"},
        ],
    },

    # 20
    {
        "slug": "20-african-wedding",
        "title": "African Wedding",
        "scenes": [
            {"line": "African wedding no be two-hour thing. Na three-day event minimum.", "clip": "call_response"},
            {"line": "Day one: introduction. Day two: traditional. Day three: white wedding. Day four: recovery.", "clip": "this_is_15"},
            {"line": "The family go come from everywhere. Including relatives you never see before in your life.", "clip": "auntie"},
            {"line": "The food budget go exceed the mortgage. This na correct priority.", "clip": "accra_market"},
            {"line": "The aso-ebi alone go bankrupt three of your friends. Them go still come. Dem dey loyal.", "clip": "the_hair"},
            {"line": "The couple go step in seven times from different entrances for the reception. Drama.", "clip": "call_response"},
            {"line": "Dem go spray so much money that the floor look like Central Bank vault.", "clip": "amapiano"},
        ],
    },

    # 21
    {
        "slug": "21-african-church",
        "title": "Sunday Service",
        "scenes": [
            {"line": "African church service no come with time limit. God get all day. So do we.", "clip": "call_response"},
            {"line": "The praise and worship alone na forty-five minutes. We have not started the sermon yet.", "clip": "east_african"},
            {"line": "The pastor call for testimony. Thirty people stand up simultaneously.", "clip": "call_response"},
            {"line": "Someone go testify that God help them find their key. The whole church rejoice.", "clip": "this_is_15"},
            {"line": "The offering go happen three times. Seed offering, special offering, thanksgiving offering.", "clip": "east_african"},
            {"line": "The sermon end. The altar call begin. We could be here until evening. Plan accordingly.", "clip": "call_response"},
            {"line": "But the jollof rice after service go make everything worth it. God is faithful.", "clip": "jollof_war"},
        ],
    },

    # 22
    {
        "slug": "22-the-side-hustle",
        "title": "The Side Hustle",
        "scenes": [
            {"line": "Every African get main job. And side hustle. And side hustle for the side hustle.", "clip": "lagos_it"},
            {"line": "Accountant by day. Poultry farmer by weekend. Landlord when the moment is right.", "clip": "nairobi_tech"},
            {"line": "This no be greed. This na survival strategy wey work very well thank you.", "clip": "lagos_it"},
            {"line": "Your colleague dey sell fabric from her car boot. Your chairman dey bake cake on order.", "clip": "accra_market"},
            {"line": "The hustle no sleep. The hustle no take holiday. The hustle send the children to school.", "clip": "nairobi_tech"},
            {"line": "When someone ask you what you do for living, the answer take five minutes minimum.", "clip": "lagos_it"},
            {"line": "Multiple streams of income. Na the African philosophy before it become business school quote.", "clip": "rwanda_calm"},
        ],
    },

    # 23
    {
        "slug": "23-the-landlord",
        "title": "The African Landlord",
        "scenes": [
            {"line": "The African landlord appear only for two occasions. Rent time. And when you enjoy yourself too much.", "clip": "this_is_22"},
            {"line": "You dey have small gathering. He materialise. From nowhere. Like spirit.", "clip": "auntie"},
            {"line": "He will inspect the compound on Sunday morning specifically. Why? Authority.", "clip": "this_is_22"},
            {"line": "Rent don go up again. Why? House need repainting. The house wey no paint since 2011.", "clip": "stop_calling"},
            {"line": "He will fix nothing. But he will know if you fix something without telling him.", "clip": "this_is_22"},
            {"line": "The landlord and the generator man sometimes na the same person. Maximum power.", "clip": "the_power"},
            {"line": "Saving to buy your own house na not just ambition. Na survival strategy. Keep saving.", "clip": "lagos_it"},
        ],
    },

    # 24
    {
        "slug": "24-lagos-traffic",
        "title": "Lagos Traffic",
        "scenes": [
            {"line": "Lagos traffic na a living thing. E breathe. E grow. E get bad days like person.", "clip": "roundabout"},
            {"line": "You think you leave early enough. Lagos think you leave too early. Sit down.", "clip": "matatu"},
            {"line": "The go-slow go teach you patience no university ever teach you.", "clip": "roundabout"},
            {"line": "Hawkers go sell you anything in traffic. Bread, phone charger, mattress. Actual mattress.", "clip": "accra_market"},
            {"line": "You go make new friend in the car beside you. You go share your life story. You go reach.", "clip": "roundabout"},
            {"line": "Google Maps dey lie for Lagos. Google Maps never live here. Google Maps don't know.", "clip": "nairobi_tech"},
            {"line": "Three hours for what should take twenty minutes. Welcome to the commercial capital of Africa.", "clip": "lagos_it"},
        ],
    },

    # 25
    {
        "slug": "25-when-rain-falls",
        "title": "When Rain Falls in Africa",
        "scenes": [
            {"line": "When African rain decide to fall, it commit completely. No half measure.", "clip": "this_is_28"},
            {"line": "The road wey you know yesterday don disappear under water today.", "clip": "roundabout"},
            {"line": "The flood no respect anybody. Not your good shoes. Not your pride.", "clip": "this_is_28"},
            {"line": "Boda boda go still move. Okada go still move. Only sensible people stop.", "clip": "matatu"},
            {"line": "Inside the chaos, somebody go see opportunity. Canoe for hire. True story.", "clip": "this_is_28"},
            {"line": "After rain, everything smell clean. The dust gone. The air fresh. Africa restored.", "clip": "mozambique"},
            {"line": "Africa and rain get complicated relationship. But when sun return, all is forgiven.", "clip": "this_is_28"},
        ],
    },

    # 26
    {
        "slug": "26-suya-at-midnight",
        "title": "Suya at Midnight",
        "scenes": [
            {"line": "It is midnight. You are not hungry. Then you smell suya from three streets away.", "clip": "accra_market"},
            {"line": "Something happen in your brain immediately. You are now hungry. You are walking.", "clip": "dakar_flavour"},
            {"line": "The mallam dey fan the skewers. The smoke rise up. This na North Star for the hungry.", "clip": "accra_market"},
            {"line": "Suya with onion, tomato, and pepper. Wrapped in old newspaper. Perfect presentation.", "clip": "dakar_flavour"},
            {"line": "You buy small. You chop. You buy more. You didn't plan this. Life happen.", "clip": "accra_market"},
            {"line": "Diet dey. Midnight suya dey. One of dem always win. You know which one.", "clip": "dakar_flavour"},
            {"line": "No regret. Only smoke, pepper, and satisfaction. This na African midnight therapy.", "clip": "accra_market"},
        ],
    },

    # 27
    {
        "slug": "27-the-pharmacist",
        "title": "The African Pharmacist",
        "scenes": [
            {"line": "For Africa, the pharmacist na the first doctor. Second doctor. Sometimes the only doctor.", "clip": "accra_market"},
            {"line": "You walk in. You describe your symptoms using hand gesture and personal theory.", "clip": "nairobi_tech"},
            {"line": "The pharmacist diagnose you in forty-five seconds. No scan. No blood test. Experience.", "clip": "accra_market"},
            {"line": "Him go give you something for the malaria, something for the stomach, and vitamins. Just in case.", "clip": "the_water"},
            {"line": "Google confirm your self-diagnosis. This na dangerous. But very relatable.", "clip": "nairobi_tech"},
            {"line": "The prescription? Na whatever work for your neighbour last time. Good enough.", "clip": "accra_market"},
            {"line": "This system probably should not work. But somehow, somehow... e dey work.", "clip": "nairobi_tech"},
        ],
    },

    # 28
    {
        "slug": "28-just-come-from-abroad",
        "title": "Just Come From Abroad",
        "scenes": [
            {"line": "Nothing prepare you for the person wey just return from abroad.", "clip": "if_youve"},
            {"line": "Three months in London and dem don forget how to eat with hand. Tragedy.", "clip": "accra_market"},
            {"line": "Dem dey complain about everything now. The heat. The traffic. The noise. The life.", "clip": "if_youve"},
            {"line": "But watch dem eat mama's cooking. All the abroad forget in approximately four bites.", "clip": "auntie"},
            {"line": "Dem go say 'back in the States' approximately every seven minutes for two weeks.", "clip": "if_youve"},
            {"line": "Then on day fifteen, dem find themselves in traffic eating boli and laughing.", "clip": "accra_market"},
            {"line": "Africa get a way of pulling you back in. Every time. Without apology.", "clip": "this_is_40"},
        ],
    },

    # 29
    {
        "slug": "29-family-whatsapp",
        "title": "The Family WhatsApp Group",
        "scenes": [
            {"line": "The family WhatsApp group na psychological experiment nobody volunteer for.", "clip": "stop_calling"},
            {"line": "Morning starts with voice note from Uncle wey is fourteen minutes long. Fourteen.", "clip": "stop_calling"},
            {"line": "Somebody post fake news article from 2016. Thirty people believe am. Twenty share am.", "clip": "nairobi_tech"},
            {"line": "The group dey silent for weeks. Then somebody drop photo wey start fight by morning.", "clip": "stop_calling"},
            {"line": "Auntie go call you because you no react to her birthday message in the group. Wahala.", "clip": "auntie"},
            {"line": "You try to leave group quietly. Mama add you back in thirty seconds. Personal record.", "clip": "stop_calling"},
            {"line": "This group dey exhaust you. This group dey entertain you. This group na your family.", "clip": "auntie"},
        ],
    },

    # 30
    {
        "slug": "30-mobile-money",
        "title": "Mobile Money Changed Everything",
        "scenes": [
            {"line": "Before mobile money, sending money across Africa na adventure story.", "clip": "nairobi_tech"},
            {"line": "Now? Your phone na the bank. Your thumb na the signature. Your face na the ID.", "clip": "rwanda_calm"},
            {"line": "M-Pesa in Kenya. MTN Mobile Money in Ghana. Opay in Nigeria. E dey everywhere now.", "clip": "nairobi_tech"},
            {"line": "Your mama for village fit receive money before you finish sending am. Magic.", "clip": "rwanda_calm"},
            {"line": "The mobile money agent dey every corner. Every. Single. Corner. Better than ATM.", "clip": "accra_market"},
            {"line": "Fintech company from Silicon Valley still dey study what Africa already solve.", "clip": "nairobi_tech"},
            {"line": "The future of money look like Africa. And Africa built am already. No need to wait.", "clip": "rwanda_calm"},
        ],
    },

    # 31
    {
        "slug": "31-village-elder",
        "title": "The Village Elder",
        "scenes": [
            {"line": "The village elder no need title on LinkedIn. The whole community know who he be.", "clip": "east_african"},
            {"line": "Him don see everything. Every generation. Every mistake. He remember all of them.", "clip": "africa_the"},
            {"line": "When him speak, everybody quiet. Even the ones wey dey on phone put the phone down.", "clip": "east_african"},
            {"line": "Him go settle dispute wey court been dey handle for three years. Before tea.", "clip": "africa_20"},
            {"line": "His proverb fit be cryptic. But the meaning always land. When you ready to hear am.", "clip": "east_african"},
            {"line": "Young people dey rush to Google. The elder already know. He dey wait for you to ask.", "clip": "africa_the"},
            {"line": "Wisdom no need charging cable. It accumulate. Slowly. Over years. Respect that.", "clip": "east_african"},
        ],
    },

    # 32
    {
        "slug": "32-african-proverbs",
        "title": "African Proverbs Hit Different",
        "scenes": [
            {"line": "If you want to go fast, go alone. If you want to go far, go together. This na Igbo wisdom.", "clip": "africa_the"},
            {"line": "The axe forget. But the tree remember. Somebody's auntie live by this proverb.", "clip": "auntie"},
            {"line": "Rain do not fall on one man's roof alone. This na Cameroon, and this na correct.", "clip": "east_african"},
            {"line": "When the music change, so does the dance. DJ, play something else abeg.", "clip": "amapiano"},
            {"line": "The child wey no get mother to suckle him will suckle from a stone. Rough but real.", "clip": "africa_20"},
            {"line": "However long the night, the dawn will break. Somebody put this on their NEPA bill.", "clip": "the_power"},
            {"line": "African proverbs carry centuries of data. In twelve words. No PhD required.", "clip": "africas_real"},
        ],
    },

    # 33
    {
        "slug": "33-naija-vs-ghana",
        "title": "Naija vs Ghana",
        "scenes": [
            {"line": "Nigeria and Ghana dey fight about everything. Everything. It is tradition now.", "clip": "jollof_war"},
            {"line": "Jollof rice. Music. Football. English pronunciation. Kelewele versus puff puff.", "clip": "accra_market"},
            {"line": "Nigerians say Ghanaians dey too slow. Ghanaians say Nigerians dey too loud. Both correct.", "clip": "jollof_war"},
            {"line": "Then Super Eagles play Black Stars. The entire friendship go on hold for ninety minutes.", "clip": "this_is_15"},
            {"line": "After match, both sides still argue about who the referee favour. Always.", "clip": "call_response"},
            {"line": "But put Naija and Ghana in room with any other nationality and watch dem become brothers.", "clip": "accra_market"},
            {"line": "The rivalry na just love with sharp edges. Same family. Different jollof.", "clip": "jollof_war"},
        ],
    },

    # 34
    {
        "slug": "34-night-market",
        "title": "The Night Market",
        "scenes": [
            {"line": "When the sun go down, another Africa come alive. Different kind of alive.", "clip": "amapiano"},
            {"line": "The night market open. The generator hum. The lantern light start.", "clip": "accra_market"},
            {"line": "Street food wey no appear in daytime materialise from nowhere. Fried yam. Bole. Akara.", "clip": "dakar_flavour"},
            {"line": "Everybody relaxed now. The hustle of day quiet down small. Night talk is different.", "clip": "accra_market"},
            {"line": "Deals happen here wey no happen in office. Relationship build over suya and cold Malta.", "clip": "dakar_flavour"},
            {"line": "The children wey suppose dey sleep dey run around like the night belong to them.", "clip": "accra_market"},
            {"line": "It do belong to them. Every African night market belong to everyone. That na the rule.", "clip": "amapiano"},
        ],
    },

    # 35
    {
        "slug": "35-african-university",
        "title": "African University Life",
        "scenes": [
            {"line": "African university student go carry textbook e no go open until the night before exam.", "clip": "nairobi_tech"},
            {"line": "The lecture hall can seat two hundred. Three hundred and forty people dey inside.", "clip": "call_response"},
            {"line": "ASUU go go on strike. School go close. You go do nothing for four months. Then resume.", "clip": "lagos_it"},
            {"line": "The canteen food na special experience. You go eat am. You go complain. You go return tomorrow.", "clip": "accra_market"},
            {"line": "Night before exam: everybody suddenly close friends, sharing notes and divine intervention.", "clip": "nairobi_tech"},
            {"line": "The invigilator dey look for expo. The students dey look for opportunity. Balance of power.", "clip": "call_response"},
            {"line": "But graduates from African university sharp. Dem build resilience no system can teach.", "clip": "rwanda_calm"},
        ],
    },

    # 36
    {
        "slug": "36-street-food-life",
        "title": "Street Food Is Sacred",
        "scenes": [
            {"line": "The best food for Africa no come from restaurant. It come from roadside. Always.", "clip": "accra_market"},
            {"line": "The aunty with the big pot behind the kiosk. She been there since before you were born.", "clip": "dakar_flavour"},
            {"line": "Her menu na whatever she cook today. You no like am? You go find another aunty.", "clip": "accra_market"},
            {"line": "The plastic chair, the enamel plate, the zinc shade roof. Fine dining, African edition.", "clip": "dakar_flavour"},
            {"line": "You will not know what the hygiene certificate say. You will also not ask. Trust the taste.", "clip": "accra_market"},
            {"line": "Tourist dey afraid. Local dey eat with confidence. The local knows something the tourist don't.", "clip": "dakar_flavour"},
            {"line": "Street food na the soul of the city. Protect the aunty with the big pot. She is culture.", "clip": "accra_market"},
        ],
    },

    # 37
    {
        "slug": "37-african-fashion",
        "title": "African Fashion Dey Hard",
        "scenes": [
            {"line": "African fashion no dey follow trend. African fashion IS the trend. Know the difference.", "clip": "the_hair"},
            {"line": "Ankara fabric wey your mama use as bedsheet in 1994 na fashion statement today. Cycle.", "clip": "braids"},
            {"line": "The tailor. The most powerful relationship in any African life. Guard am carefully.", "clip": "the_hair"},
            {"line": "You give tailor your inspo picture. What you get back go be... interpretation. Unique.", "clip": "braids"},
            {"line": "But when it work, when the tailor nail am, you go walk into the party like you own am.", "clip": "the_hair"},
            {"line": "Beads, gele, agbada, kente. Every fabric carry a story. Every colour carry meaning.", "clip": "braids"},
            {"line": "Paris dey talk about runway. Africa been on the runway since before runway had a name.", "clip": "the_hair"},
        ],
    },

    # 38
    {
        "slug": "38-the-beach",
        "title": "African Beach Life",
        "scenes": [
            {"line": "Africa get more coastline than most people know. And the beaches dey hit different.", "clip": "mozambique"},
            {"line": "The water warm. The sand fine. The coconut vendor dey wait for you specifically.", "clip": "mozambique"},
            {"line": "Beach boys go try sell you everything. Sunglasses, drumming lesson, boat ride, destiny.", "clip": "dakar_flavour"},
            {"line": "African beach sunset na free experience. No filter needed. No photographer needed.", "clip": "mozambique"},
            {"line": "The ocean wey wash this shore been washing am for ten thousand years. That na context.", "clip": "nile"},
            {"line": "From Dakar to Mombasa, Cape Town to Lagos. All of am beautiful. All of am home.", "clip": "mozambique"},
            {"line": "Sit down. Breathe. The Indian Ocean dey patient. She go wait for you.", "clip": "mozambique"},
        ],
    },

    # 39
    {
        "slug": "39-african-funeral",
        "title": "African Funeral: A Celebration",
        "scenes": [
            {"line": "If you attend African funeral and expect sadness only, you come to wrong event.", "clip": "east_african"},
            {"line": "The burial go happen. The grief go be real. Then the reception go start.", "clip": "call_response"},
            {"line": "The food dem cook enough to feed a small nation. The deceased would have wanted this.", "clip": "accra_market"},
            {"line": "In Ghana, the pallbearers go dance with the coffin. The whole world now know this.", "clip": "dakar_flavour"},
            {"line": "Aunties go be fine. Uncles go crack jokes. The dead would also be laughing, abi?", "clip": "east_african"},
            {"line": "Life na short. The celebration must match the grief. This na African logic. Sound logic.", "clip": "call_response"},
            {"line": "We mourn loudly. We celebrate loudly. We love loudly. This na Africa.", "clip": "africa_the"},
        ],
    },

    # 40
    {
        "slug": "40-braai-nation",
        "title": "The Braai",
        "scenes": [
            {"line": "South Africa get one national language everybody understand. The language of braai.", "clip": "braai"},
            {"line": "The braai master na the chief. Nobody question his timing. Nobody question his fire.", "clip": "braai"},
            {"line": "He will tell you the meat not ready. You will wait. When it ready, you will understand.", "clip": "braai"},
            {"line": "Boerewors, chops, chicken, corn. All of am speaking together on the grid. Beautiful.", "clip": "braai"},
            {"line": "Beer open. Stories start. Old stories, new argument, same ending: another braai.", "clip": "cape_town"},
            {"line": "The braai no end when the food done. The braai end when somebody have to work tomorrow.", "clip": "braai"},
            {"line": "This na South African institution. Protected. Sacred. Blazing hot. Beautiful.", "clip": "cape_town"},
        ],
    },

    # 41
    {
        "slug": "41-east-african-food",
        "title": "East African Food Is Underrated",
        "scenes": [
            {"line": "The whole world dey argue about who get best food. East Africa dey there, not arguing.", "clip": "east_african"},
            {"line": "Injera from Ethiopia. Flat, sour, perfect. Fork is not invited to this dinner.", "clip": "addis_ababa"},
            {"line": "Ugali from Kenya. Ugali no come with apology. You eat am with everything or nothing.", "clip": "nairobi_tech"},
            {"line": "Nyama choma, roasted meat, eaten with bare hands, beside a river, at sunset. Philosophy.", "clip": "east_african"},
            {"line": "Suaguu, pilau, biriyani, samosa. East Africa get Indian Ocean seasoning for centuries.", "clip": "mozambique"},
            {"line": "The food quiet. No marketing. No hype. Just flavour that speak for itself.", "clip": "east_african"},
            {"line": "East African food no beg for recognition. The recognition go come. Be patient.", "clip": "addis_ababa"},
        ],
    },

    # 42
    {
        "slug": "42-the-roundabout",
        "title": "The African Roundabout",
        "scenes": [
            {"line": "The roundabout na the closest thing Africa get to organised chaos. Emphasis on chaos.", "clip": "roundabout"},
            {"line": "In theory, you yield to traffic already inside. In practice, everybody dey inside now.", "clip": "roundabout"},
            {"line": "Eye contact dey critical. One blink mean you yield. No blink mean you go through.", "clip": "matatu"},
            {"line": "The danfo go enter from angle wey no exist on any map. This na talent.", "clip": "roundabout"},
            {"line": "Commercial driver go do U-turn inside roundabout. Confidence is his only gear.", "clip": "matatu"},
            {"line": "Somehow, nobody die. Somehow, traffic flow. Somehow, e work. Africa find a way.", "clip": "roundabout"},
            {"line": "The roundabout na metaphor for African governance. Everybody moving. Nobody yielding.", "clip": "lagos_it"},
        ],
    },

    # 43
    {
        "slug": "43-accra-market-day",
        "title": "Accra Market Day",
        "scenes": [
            {"line": "Makola Market for Accra na one of the great wonders of the trading world.", "clip": "accra_market"},
            {"line": "The market woman know exchange rate, stock price, and your mother's maiden name.", "clip": "accra_market"},
            {"line": "Everything dey for sale. You just need to know where to look. And who to ask.", "clip": "dakar_flavour"},
            {"line": "Colour, noise, smell, fabric, shout, laughter, bargain. All at the same time. Always.", "clip": "accra_market"},
            {"line": "The market women run this economy. No spreadsheet. No Excel. No MBA. Only result.", "clip": "dakar_flavour"},
            {"line": "Try to rush through Makola. Makola will humble you. Makola has all day.", "clip": "accra_market"},
            {"line": "This market been here long before the shopping mall. It go be here long after.", "clip": "dakar_flavour"},
        ],
    },

    # 44
    {
        "slug": "44-dakar-flavour",
        "title": "Dakar, Senegal",
        "scenes": [
            {"line": "Dakar na the city wey wake up beautiful and go to sleep even more beautiful.", "clip": "dakar_flavour"},
            {"line": "The Atlantic Ocean dey on three sides. Dakar no get option but to be dramatic.", "clip": "mozambique"},
            {"line": "Thieboudienne, the national dish, na argument settler. Ghana jollof, sit down.", "clip": "dakar_flavour"},
            {"line": "Teranga na Wolof word for hospitality. Senegal practice it daily, naturally, without performance.", "clip": "dakar_flavour"},
            {"line": "The wrestling tradition, lamb, go draw crowd bigger than any concert anywhere.", "clip": "call_response"},
            {"line": "Dakar fashion, Dakar music, Dakar art. West Africa dey express itself loudest here.", "clip": "dakar_flavour"},
            {"line": "If you no visit Dakar, the city no lose. You lose. Think about that.", "clip": "dakar_flavour"},
        ],
    },

    # 45
    {
        "slug": "45-rwanda-rising",
        "title": "Rwanda: The Come-Up",
        "scenes": [
            {"line": "Kigali, Rwanda. The cleanest city on the continent. No, seriously. Check for yourself.", "clip": "rwanda_calm"},
            {"line": "Plastic bag? Banned. Littering? That thing no happen here. Consequence serious.", "clip": "rwanda_calm"},
            {"line": "The gorilla trekking, the hills, the thousand hills wey gave this country its name.", "clip": "africa_the"},
            {"line": "Fastest internet in Africa. Forty percent women in parliament. E happen here first.", "clip": "rwanda_calm"},
            {"line": "From heartbreak so deep it challenge human understanding, Rwanda choose to build.", "clip": "africa_20"},
            {"line": "Every year, Umuganda. One Saturday per month, the whole country clean together. Together.", "clip": "rwanda_calm"},
            {"line": "Rwanda no ask for pity. Rwanda ask for partnership. Very different request. Note am.", "clip": "rwanda_calm"},
        ],
    },

    # 46
    {
        "slug": "46-the-nile",
        "title": "The Nile Never Lies",
        "scenes": [
            {"line": "The Nile been flowing before human beings agree on anything. Still flowing.", "clip": "nile"},
            {"line": "Longest river on earth, maybe. Source still under debate after six thousand years.", "clip": "nile"},
            {"line": "Egypt built civilisation beside am. Sudan, Ethiopia, Uganda, Rwanda. All of dem drink from same source.", "clip": "africa_the"},
            {"line": "Cleopatra swim this water. Ancient traders paddle this water. The water no care who.", "clip": "nile"},
            {"line": "Now dam politics on the Nile. Ethiopia build Grand Renaissance Dam. Egypt dey worry.", "clip": "africa_20"},
            {"line": "The river don see empires rise and fall. Your dispute na small thing to the Nile.", "clip": "nile"},
            {"line": "The Nile dey patient. The Nile always win. The Nile go still dey here. Relax.", "clip": "africas_real"},
        ],
    },

    # 47
    {
        "slug": "47-sahara-scale",
        "title": "The Sahara Is Not a Joke",
        "scenes": [
            {"line": "The Sahara Desert na the size of United States of America. Let that land.", "clip": "sahara"},
            {"line": "Not the small USA in your imagination. The actual USA. The whole thing. Plus extra.", "clip": "sahara"},
            {"line": "Nine million square kilometres of sand, rock, and absolute silence.", "clip": "africa_the"},
            {"line": "Temperature wey reach seventy degree Celsius. At the surface. In summer. Respect.", "clip": "sahara"},
            {"line": "But life dey here. Tuareg people been crossing this desert for three thousand years.", "clip": "africa_20"},
            {"line": "The oasis towns, the camel routes, the ancient salt trade. Civilisation inside sand.", "clip": "sahara"},
            {"line": "The Sahara na the largest hot desert on earth. Africa contain it like small matter.", "clip": "africas_real"},
        ],
    },

    # 48
    {
        "slug": "48-mozambique-ocean",
        "title": "Mozambique & The Ocean",
        "scenes": [
            {"line": "The Indian Ocean wey border Mozambique na the most underrated water on earth.", "clip": "mozambique"},
            {"line": "Crystal clear. Warm. Coral reef and dugong and whale shark dey peacefully together.", "clip": "mozambique"},
            {"line": "Bazaruto Archipelago. Quirimbas. Places wey make Instagram look like rough draft.", "clip": "mozambique"},
            {"line": "The Portuguese leave language. They leave architecture. They also leave some good bread.", "clip": "dakar_flavour"},
            {"line": "But the ocean was here before them and continue after. The ocean no receive visa.", "clip": "mozambique"},
            {"line": "Piri piri prawns on beach. Fresh from the water. Beside the water. This na correct living.", "clip": "mozambique"},
            {"line": "Mozambique still waking up to its own beauty. But the ocean been knowing. Since beginning.", "clip": "mozambique"},
        ],
    },

    # 49
    {
        "slug": "49-addis-ababa",
        "title": "Addis Ababa: The Capital",
        "scenes": [
            {"line": "Addis Ababa. Capital of Ethiopia. Diplomatic capital of entire Africa. No small achievement.", "clip": "addis_ababa"},
            {"line": "The African Union headquarter dey here. Fifty-five nations. One building. In Addis.", "clip": "africa_the"},
            {"line": "Ethiopian coffee ceremony na the original coffee culture. Before your hipster cafe open.", "clip": "addis_ababa"},
            {"line": "Three rounds of coffee. Minimum. To leave before three rounds na insult. Plan your time.", "clip": "east_african"},
            {"line": "Injera, tibs, kitfo, doro wat. Ethiopian food build community. You eat from same plate.", "clip": "addis_ababa"},
            {"line": "Addis sit at 2,400 metres altitude. The air thin. The city lively. Contradiction and beauty.", "clip": "africa_20"},
            {"line": "Ethiopia never colonised. Never fully. And Addis Ababa stand as proof of that fact.", "clip": "addis_ababa"},
        ],
    },

    # 50
    {
        "slug": "50-this-is-africa",
        "title": "This Is Africa",
        "scenes": [
            {"line": "This na Africa. Fifty-four countries. Wey no be the same. Not even close.", "clip": "this_is_40"},
            {"line": "One billion four hundred million people. Wey all get different story. Different flavour.", "clip": "africas_real"},
            {"line": "The continent wey the rest of the world been telling stories about, without asking.", "clip": "africa_the"},
            {"line": "But Africa dey tell her own story now. Loud, sharp, funny, true, complex, beautiful.", "clip": "this_is_40"},
            {"line": "The tech, the music, the food, the fashion, the wisdom. All dey export now.", "clip": "africa_20"},
            {"line": "You been counting Africa out for a long time. Africa never dey count herself out.", "clip": "africas_real"},
            {"line": "This na Africa. The continent wey rise every morning and choose to be extraordinary. Every day.", "clip": "this_is_40"},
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
    filename = CLIP_MAP[slug]
    p = CLIPS_DIR / filename
    if not p.exists():
        raise FileNotFoundError(f"Clip not found: {p}")
    return p


def make_tts(client: OpenAI, text: str, out: Path) -> None:
    if out.exists():
        return
    log(f"      TTS: {text[:70]}...")
    out.parent.mkdir(parents=True, exist_ok=True)
    kwargs: dict = dict(model=TTS_MODEL, voice=TTS_VOICE, input=text, response_format="mp3")
    if TTS_INSTRUCTIONS:
        kwargs["instructions"] = TTS_INSTRUCTIONS
    with client.audio.speech.with_streaming_response.create(**kwargs) as r:
        r.stream_to_file(out)
    # Speed up after generation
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
    run_cmd([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(txt), "-c", "copy", str(out),
    ], label=label)


def srt_timestamp(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h = ms // 3_600_000; ms %= 3_600_000
    m = ms // 60_000;    ms %= 60_000
    s = ms // 1000;      ms %= 1000
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def write_srt(scenes_timed: list[dict], path: Path) -> None:
    """Write SRT subtitle file from timed scenes."""
    lines = []
    for i, sc in enumerate(scenes_timed, 1):
        lines += [
            str(i),
            f"{srt_timestamp(sc['start'])} --> {srt_timestamp(sc['end'])}",
            sc["line"],
            "",
        ]
    path.write_text("\n".join(lines), encoding="utf-8")


def mux(video: Path, audio: Path, srt: Path | None, out: Path) -> None:
    cmd = ["ffmpeg", "-y", "-i", str(video), "-i", str(audio)]
    if srt and srt.exists():
        # Escape colon in Windows-style paths for ffmpeg subtitles filter
        srt_escaped = str(srt).replace("\\", "/").replace(":", "\\:")
        vf = (
            f"subtitles='{srt_escaped}':"
            "force_style='FontName=Arial,FontSize=14,Bold=1,"
            "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
            "BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=60'"
        )
        cmd += ["-vf", vf]
    cmd += ["-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(out)]
    run_cmd(cmd, label="mux+subs")


def apply_atempo(path: Path, speed: float) -> None:
    """Apply audio speed change in-place, chaining atempo filters if speed < 0.5."""
    if abs(speed - 1.0) < 0.02:
        return
    # atempo accepts 0.5–2.0; chain for values outside that range
    filters = []
    s = speed
    while s < 0.5:
        filters.append("atempo=0.5")
        s /= 0.5
    while s > 2.0:
        filters.append("atempo=2.0")
        s /= 2.0
    filters.append(f"atempo={s:.4f}")
    tmp = path.with_suffix(".tempo_tmp.mp3")
    run_cmd(["ffmpeg", "-y", "-i", str(path), "-filter:a", ",".join(filters), str(tmp)])
    tmp.replace(path)


# ── Build one video ───────────────────────────────────────────────────────────
def build_video(client: OpenAI, video: dict, idx: int, total: int) -> None:
    slug = video["slug"]
    title = video["title"]
    scenes = video["scenes"]

    log(f"\n{'='*62}")
    log(f"  [{idx+1}/{total}] {title}")
    log(f"{'='*62}")

    out_path = OUTPUT_DIR / f"{slug}.mp4"
    if out_path.exists():
        log(f"  Skipping (already done): {out_path.name}")
        return

    work_dir = TEMP_DIR / slug
    work_dir.mkdir(parents=True, exist_ok=True)

    # 1 ── TTS per scene ───────────────────────────────────────────────────────
    log("  Generating TTS narration...")
    audio_paths: list[Path] = []
    for i, scene in enumerate(scenes):
        ap = work_dir / f"audio_{i:02}.mp3"
        make_tts(client, scene["line"], ap)
        audio_paths.append(ap)

    # 2 ── Measure durations ───────────────────────────────────────────────────
    durations = [ffprobe_duration(p) for p in audio_paths]
    total_tts = sum(durations)
    gap = 0.3  # brief pause between lines
    log(f"  TTS total: {total_tts:.1f}s  ({len(scenes)} scenes, +{gap*len(scenes):.1f}s gaps = {total_tts + gap*len(scenes):.1f}s)")

    # 3 ── Trim a video segment per scene + silence gap ────────────────────────
    log("  Trimming clips...")
    video_segs: list[Path] = []
    audio_segs: list[Path] = []
    clip_offsets: dict[str, float] = {}

    for i, (scene, dur) in enumerate(zip(scenes, durations)):
        cs = scene["clip"]
        src = clip_path(cs)
        offset = clip_offsets.get(cs, 0.0)

        # Video: trim to scene audio duration + gap
        seg_dur = dur + gap
        vseg = work_dir / f"vseg_{i:02}.mp4"
        trim_clip(src, vseg, seg_dur, offset)
        clip_offsets[cs] = offset + seg_dur
        video_segs.append(vseg)

        # Audio: pad scene audio with silence gap
        aseg = work_dir / f"aseg_{i:02}.mp3"
        if not aseg.exists():
            silence_dur = gap
            run_cmd([
                "ffmpeg", "-y",
                "-i", str(audio_paths[i]),
                "-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono",
                "-filter_complex",
                f"[1:a]atrim=duration={silence_dur}[sil];[0:a][sil]concat=n=2:v=0:a=1[out]",
                "-map", "[out]",
                "-c:a", "libmp3lame", "-ar", "24000",
                str(aseg),
            ])
        audio_segs.append(aseg)

    # 4 ── Concat video + audio ────────────────────────────────────────────────
    log("  Concatenating...")
    raw_video = work_dir / "raw_video.mp4"
    raw_audio = work_dir / "raw_audio.mp3"
    concat_files(video_segs, raw_video, label="concat_v")
    concat_files(audio_segs, raw_audio, label="concat_a")

    # 5 ── Build SRT from scene timings ────────────────────────────────────────
    srt_path = work_dir / "subs.srt"
    t = 0.0
    scenes_timed = []
    for scene, dur in zip(scenes, durations):
        scenes_timed.append({"line": scene["line"], "start": t, "end": t + dur})
        t += dur + gap
    write_srt(scenes_timed, srt_path)

    # 6 ── Mux with burned-in subtitles ────────────────────────────────────────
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

    log("=== Africa Comedy Videos — 50 × 60s ===")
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
