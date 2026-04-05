#!/usr/bin/env python3
"""
africa_comedy_english.py

50 funny ~35s TikTok videos using Africa hero footage.
Normal English narration. Sharp, dry-wit comedy.
Uses OpenAI TTS + ffmpeg. Outputs 1080x1920 (9:16) portrait.

Run: python3 africa_comedy_english.py
Env: OPENAI_API_KEY required. Reads /opt/vidcreate/env.sh if present.
Output: /opt/vidcreate/output/africa-comedy-english/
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
OUTPUT_DIR = Path("/opt/vidcreate/output/africa-comedy-english")
TEMP_DIR   = Path("/opt/vidcreate/temp/africa-comedy-english")

WIDTH, HEIGHT, FPS = 1080, 1920, 30

TTS_MODEL = "gpt-4o-mini-tts"
TTS_VOICE = "onyx"
TTS_INSTRUCTIONS = (
    "Fast, punchy comedy narrator. Dry wit, deadpan delivery. "
    "Like a sharp BBC presenter who finds everything quietly hilarious. "
    "Quick pace — hit the punchlines and move on immediately. "
    "Warm but never slow. Confident. Slightly knowing."
)
SPEECH_SPEED = 1.35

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

# ── 50 Video definitions ──────────────────────────────────────────────────────
VIDEOS: list[dict] = [

    # 01
    {
        "slug": "01-jollof-war",
        "title": "The Jollof War",
        "scenes": [
            {"line": "Let's talk about the most important conflict in human history.", "clip": "jollof_war"},
            {"line": "No armies. No borders. Just rice. Jollof rice.", "clip": "accra_market"},
            {"line": "Nigeria claims they invented it. Ghana says they perfected it. Both are wrong.", "clip": "jollof_war"},
            {"line": "Senegal said nothing, because Thieboudienne already won and they know it.", "clip": "dakar_flavour"},
            {"line": "The United Nations has absolutely no jurisdiction here.", "clip": "jollof_war"},
            {"line": "Academics call it seasoning-based geopolitics. We call it Tuesday.", "clip": "accra_market"},
            {"line": "There is no winner. There is only flavour. And the flavour is eternal.", "clip": "dakar_flavour"},
        ],
    },

    # 02
    {
        "slug": "02-african-auntie",
        "title": "The African Auntie",
        "scenes": [
            {"line": "Nothing on earth holds more power than an African auntie. Nothing.", "clip": "auntie"},
            {"line": "She knows everything. Sees everything. Remembers that thing you did in 2009.", "clip": "auntie"},
            {"line": "She will call you seventeen times and then ask why you didn't pick up.", "clip": "stop_calling"},
            {"line": "She will feed you until movement becomes physically impossible. This is love.", "clip": "auntie"},
            {"line": "She has opinions on your weight, your career, your partner, and your posture.", "clip": "stop_calling"},
            {"line": "She is always right. Even when she's wrong. Especially when she's wrong.", "clip": "auntie"},
            {"line": "One day you'll understand. Today is not that day. Eat something first.", "clip": "stop_calling"},
        ],
    },

    # 03
    {
        "slug": "03-african-time",
        "title": "African Time: A Documentary",
        "scenes": [
            {"line": "In Africa, time is more of a concept than a commitment.", "clip": "time_is"},
            {"line": "When someone says they're five minutes away...", "clip": "one_minute"},
            {"line": "...they are still at home. Looking for their keys. And their other shoe.", "clip": "roundabout"},
            {"line": "The event starts at seven. Actual start time: nine forty-five. Optimistically.", "clip": "time_is"},
            {"line": "This isn't disorganisation. It's a different relationship with the universe.", "clip": "one_minute"},
            {"line": "One minute can stretch to four hours. This has happened to everyone. Every time.", "clip": "roundabout"},
            {"line": "Africa runs on its own timezone. And honestly? It's working out fine.", "clip": "time_is"},
        ],
    },

    # 04
    {
        "slug": "04-street-barbers",
        "title": "The Street Barber",
        "scenes": [
            {"line": "The African street barber is an artist. A therapist. A philosopher with clippers.", "clip": "street_barbers"},
            {"line": "No portfolio. No booking app. Only reputation and extraordinary confidence.", "clip": "street_barbers"},
            {"line": "You describe what you want. He delivers something considerably better.", "clip": "the_hair"},
            {"line": "He'll also explain what's wrong with your government, your team, and your life choices.", "clip": "street_barbers"},
            {"line": "The braiding ladies work on an entirely different schedule. In at ten. Out on Thursday.", "clip": "braids"},
            {"line": "It costs more than expected. You pay without question.", "clip": "the_hair"},
            {"line": "Because you are beautiful now. And that is genuinely priceless.", "clip": "braids"},
        ],
    },

    # 05
    {
        "slug": "05-matatu-chronicles",
        "title": "The Matatu Chronicles",
        "scenes": [
            {"line": "The matatu is Kenya's contribution to world art. And world terror.", "clip": "matatu"},
            {"line": "Part bus. Part nightclub. Part religious experience you never asked for.", "clip": "matatu"},
            {"line": "The conductor hangs out of the door at full speed and calmly asks if you need change.", "clip": "roundabout"},
            {"line": "The sound system is louder than your thoughts, your anxiety, and your will to resist.", "clip": "matatu"},
            {"line": "Speed limits on this route are politely and consistently ignored.", "clip": "roundabout"},
            {"line": "You arrive feeling spiritually transformed. Or mildly traumatised. Same thing.", "clip": "nairobi_tech"},
            {"line": "Welcome to Kenya. Please hold on to something.", "clip": "roundabout"},
        ],
    },

    # 06
    {
        "slug": "06-sachet-water",
        "title": "Sachet Water Supremacy",
        "scenes": [
            {"line": "The sachet. Thirty pesewas. No branding. No celebrity. No marketing campaign.", "clip": "sachet_water"},
            {"line": "Just pure, cold, perfect water in a small plastic bag. This is genius.", "clip": "the_water"},
            {"line": "You bite the corner. You drink. You are briefly at peace with everything.", "clip": "sachet_water"},
            {"line": "Bottled water companies spent billions on advertising.", "clip": "accra_market"},
            {"line": "The sachet needs nothing. It simply exists. Perfectly. Quietly. Winning.", "clip": "sachet_water"},
            {"line": "Tourists don't understand. That's fine. More for everyone else.", "clip": "the_water"},
            {"line": "Welcome to West Africa. Here is some pure water. You are very welcome.", "clip": "accra_market"},
        ],
    },

    # 07
    {
        "slug": "07-amapiano-friday",
        "title": "Amapiano Friday",
        "scenes": [
            {"line": "Friday evening in Cape Town. The braai is lit. The log drum is calling.", "clip": "amapiano"},
            {"line": "Amapiano wasn't invented. It was discovered. It was always inside all of us.", "clip": "amapiano"},
            {"line": "You can be completely sober and still feel this music in your knees. This is documented.", "clip": "cape_town"},
            {"line": "The meat isn't ready. The music doesn't stop. These are the only two rules.", "clip": "braai"},
            {"line": "Someone's uncle is currently dancing in a way that defies human anatomy.", "clip": "amapiano"},
            {"line": "Nobody went home when they said they would. Nobody ever does.", "clip": "cape_town"},
            {"line": "This is South Africa on a Friday. This is the real GDP.", "clip": "braai"},
        ],
    },

    # 08
    {
        "slug": "08-silicon-savanna",
        "title": "Silicon Savanna",
        "scenes": [
            {"line": "They said Africa had no tech industry. They said this out loud.", "clip": "nairobi_tech"},
            {"line": "Nairobi said: hold my M-Pesa.", "clip": "nairobi_tech"},
            {"line": "Lagos said: let me raise fifty million dollars first. Back in a moment.", "clip": "lagos_it"},
            {"line": "Kigali said nothing. They were busy building the fastest internet on the continent.", "clip": "rwanda_calm"},
            {"line": "The Silicon Savanna is not a metaphor. It is a very large, continent-sized flex.", "clip": "lagos_it"},
            {"line": "Your startup has free snacks and a ping pong table. How lovely.", "clip": "nairobi_tech"},
            {"line": "Ours has forty million customers and an entirely different continent. We'll be fine.", "clip": "rwanda_calm"},
        ],
    },

    # 09
    {
        "slug": "09-call-and-response",
        "title": "Call and Response",
        "scenes": [
            {"line": "Africa has always known something the rest of the world is still learning.", "clip": "call_response"},
            {"line": "Everything is a conversation.", "clip": "east_african"},
            {"line": "The market is a conversation. The music is a conversation. The traffic is a negotiation.", "clip": "accra_market"},
            {"line": "The preacher calls. The congregation responds. Nobody is passive in this church.", "clip": "call_response"},
            {"line": "The drummer calls. The dancer responds. The crowd cannot help but join.", "clip": "east_african"},
            {"line": "Even the roundabout is a dialogue. Assertive, yes, but still a dialogue.", "clip": "roundabout"},
            {"line": "This isn't chaos. This is jazz. This is Africa talking to itself.", "clip": "call_response"},
        ],
    },

    # 10
    {
        "slug": "10-africa-actually",
        "title": "Africa, Actually",
        "scenes": [
            {"line": "Africa is not a country. Let's start there.", "clip": "africa_the"},
            {"line": "Fifty-four countries. Three thousand languages. Every climate that exists.", "clip": "sahara"},
            {"line": "Sahara in the north. Rainforest in the middle. Perfect coastline absolutely everywhere.", "clip": "mozambique"},
            {"line": "The Nile has been flowing for millions of years. Nobody agrees where it starts. This is fine.", "clip": "nile"},
            {"line": "It contains everything. Every flavour. Every rhythm. Every landscape ever imagined.", "clip": "africas_real"},
            {"line": "Every time the world counts Africa out, Africa posts a continent-sized comeback.", "clip": "africa_20"},
            {"line": "This is Africa. Already home. Never needed your approval. Never will.", "clip": "africas_real"},
        ],
    },

    # 11
    {
        "slug": "11-nepa-took-the-light",
        "title": "NEPA Took the Light",
        "scenes": [
            {"line": "You're watching the final. Your phone is charging. Life is good.", "clip": "the_power"},
            {"line": "Then the power goes out.", "clip": "the_power"},
            {"line": "The darkness arrives fast. Like betrayal. Like the electricity board has a personal grudge.", "clip": "this_is_22"},
            {"line": "The man with the generator in the compound is now the most important person in the neighbourhood.", "clip": "lagos_it"},
            {"line": "You hear it start from three houses away. The sound of salvation.", "clip": "the_power"},
            {"line": "You charge everything. Phone, laptop, your soul. Before it goes again.", "clip": "this_is_22"},
            {"line": "NEPA. Never Expect Power Always. But we love this country anyway.", "clip": "the_power"},
        ],
    },

    # 12
    {
        "slug": "12-danfo-driver",
        "title": "The Danfo Driver",
        "scenes": [
            {"line": "The danfo driver operates by his own rules. Different from law. Different from physics.", "clip": "roundabout"},
            {"line": "He will create a lane where no lane exists. He is the lane now.", "clip": "matatu"},
            {"line": "The conductor shouts your destination like it's a personal accusation.", "clip": "matatu"},
            {"line": "Change? They don't do change here. You should have planned better.", "clip": "roundabout"},
            {"line": "The bus stops anywhere. Traffic lights are a suggestion. U-turns are always available.", "clip": "matatu"},
            {"line": "Nine people are seated where five should sit. This is African physics.", "clip": "roundabout"},
            {"line": "Lagos will Lagos. It never ends. Now please move out of the way.", "clip": "lagos_it"},
        ],
    },

    # 13
    {
        "slug": "13-african-parents",
        "title": "African Parents",
        "scenes": [
            {"line": "African parents raise you with love, discipline, and strategic silence.", "clip": "auntie"},
            {"line": "You bring home a B. They ask where the A went.", "clip": "stop_calling"},
            {"line": "You bring home an A. They ask why it isn't an A-plus. School is not a joke.", "clip": "auntie"},
            {"line": "The belt is always somewhere. You don't know where. That uncertainty is the punishment.", "clip": "stop_calling"},
            {"line": "Doctor, lawyer, or engineer. Three acceptable careers. Everything else is a hobby.", "clip": "auntie"},
            {"line": "But they will show up to your graduation and cry. Every parent. Every single time.", "clip": "this_is_15"},
            {"line": "African parents aren't perfect. But they try incredibly hard. We see you.", "clip": "auntie"},
        ],
    },

    # 14
    {
        "slug": "14-pepper-soup-night",
        "title": "Pepper Soup Night",
        "scenes": [
            {"line": "You have a headache. You're sick. You're cold. There is one solution.", "clip": "accra_market"},
            {"line": "Pepper soup. Hot pepper soup that makes your nose run immediately.", "clip": "dakar_flavour"},
            {"line": "This isn't food. This is medicine. Traditional medicine that tastes better than any tablet.", "clip": "accra_market"},
            {"line": "Your mother brings it. You sweat. You cry slightly. Then you feel better.", "clip": "auntie"},
            {"line": "Goat meat pepper soup specifically is West African penicillin. This is a fact.", "clip": "dakar_flavour"},
            {"line": "The hospital exists. But pepper soup comes first.", "clip": "accra_market"},
            {"line": "Trust the process. Trust the pepper. Trust your mother.", "clip": "auntie"},
        ],
    },

    # 15
    {
        "slug": "15-owambe-season",
        "title": "Owambe Season",
        "scenes": [
            {"line": "Owambe. Yoruba word. English translation: controlled chaos with excellent food.", "clip": "call_response"},
            {"line": "The invitation says noon. Real start time is four. Food arrives at seven.", "clip": "time_is"},
            {"line": "The aso-ebi fabric will cost you. But you must match. Not matching is a social crime.", "clip": "the_hair"},
            {"line": "The DJ plays one song for thirty minutes because nobody wants it to end.", "clip": "amapiano"},
            {"line": "Aunties spray money on the couple like they're watering plants. This is a blessing.", "clip": "auntie"},
            {"line": "Small chops will circulate. You will eat more than planned. Every single time.", "clip": "accra_market"},
            {"line": "The party doesn't end. It just moves to the next venue. Welcome to Nigerian weekends.", "clip": "call_response"},
        ],
    },

    # 16
    {
        "slug": "16-okada-nation",
        "title": "Okada Nation",
        "scenes": [
            {"line": "When traffic is impossible and time is short, there is exactly one solution.", "clip": "roundabout"},
            {"line": "The okada. A motorcycle taxi that fears nothing and knows every shortcut.", "clip": "matatu"},
            {"line": "You sit behind. You hold on. Your life is now in a stranger's hands.", "clip": "roundabout"},
            {"line": "He will cut through a gap a bicycle would hesitate at. You close your eyes.", "clip": "matatu"},
            {"line": "He will deliver you. Maybe not exactly where you asked. But close enough.", "clip": "roundabout"},
            {"line": "The fare is negotiable. Everything in Africa is negotiable.", "clip": "accra_market"},
            {"line": "You arrive. You're alive. You pay. You thank God. That's how it goes.", "clip": "matatu"},
        ],
    },

    # 17
    {
        "slug": "17-market-haggling",
        "title": "Market Haggling",
        "scenes": [
            {"line": "The first price quoted at an African market is fiction. Beautiful, creative fiction.", "clip": "accra_market"},
            {"line": "The seller knows it. You know it. Everyone knows it. But the dance must happen.", "clip": "accra_market"},
            {"line": "You look at the item with profound disappointment. Like it has personally let you down.", "clip": "dakar_flavour"},
            {"line": "You offer half. They act wounded. You start walking away. Slowly.", "clip": "accra_market"},
            {"line": "They call you back. You try not to smile. You turn around with a serious face.", "clip": "dakar_flavour"},
            {"line": "You meet somewhere in the middle. Both parties feel like they won. That's the point.", "clip": "accra_market"},
            {"line": "No haggle, no purchase. This is culture. This is sport. This is life.", "clip": "dakar_flavour"},
        ],
    },

    # 18
    {
        "slug": "18-football-sunday",
        "title": "Football Sunday in Africa",
        "scenes": [
            {"line": "Sunday morning: church. Sunday afternoon: football. This is the African schedule.", "clip": "this_is_15"},
            {"line": "The match begins. Every man becomes a tactical analyst within seconds.", "clip": "lagos_it"},
            {"line": "The referee makes one decision. Twenty-seven people explain why he's wrong. Simultaneously.", "clip": "call_response"},
            {"line": "The goalkeeper misses a save. Someone will accuse him of witchcraft. Every time.", "clip": "nairobi_tech"},
            {"line": "Your team scores. The whole compound hears. The whole street hears. The whole area.", "clip": "call_response"},
            {"line": "Your team loses. Silence. Painful, total, catastrophic silence.", "clip": "lagos_it"},
            {"line": "Next Sunday, same place, same passion, same insults to the referee. We never learn.", "clip": "this_is_15"},
        ],
    },

    # 19
    {
        "slug": "19-the-generator",
        "title": "The Generator",
        "scenes": [
            {"line": "In Africa, the man with the generator in the compound holds special power.", "clip": "the_power"},
            {"line": "Not electrical power. Social power. Political power. Neighbourhood power.", "clip": "lagos_it"},
            {"line": "He decides who gets a socket, who gets an extension, who gets included or excluded.", "clip": "the_power"},
            {"line": "Generator fuel is currency. You bring fuel, you get light. This is the arrangement.", "clip": "this_is_22"},
            {"line": "It goes off at eleven. Not because fuel ran out. To assert dominance.", "clip": "the_power"},
            {"line": "The generator mechanic is the most powerful man on the street. Respect him.", "clip": "lagos_it"},
            {"line": "One day we'll have stable electricity. Until then, please bring fuel.", "clip": "the_power"},
        ],
    },

    # 20
    {
        "slug": "20-african-wedding",
        "title": "African Wedding",
        "scenes": [
            {"line": "An African wedding is not a two-hour event. It's a three-day minimum.", "clip": "call_response"},
            {"line": "Day one: introduction. Day two: traditional. Day three: white wedding. Day four: recovery.", "clip": "this_is_15"},
            {"line": "Family arrives from everywhere. Including relatives you have never seen in your life.", "clip": "auntie"},
            {"line": "The food budget will exceed the mortgage. This is correct prioritisation.", "clip": "accra_market"},
            {"line": "The matching fabric alone will bankrupt three of your friends. They'll still come.", "clip": "the_hair"},
            {"line": "The couple will make seven separate entrances at the reception. Pure theatre.", "clip": "call_response"},
            {"line": "They will spray so much money the floor looks like a central bank vault.", "clip": "amapiano"},
        ],
    },

    # 21
    {
        "slug": "21-african-church",
        "title": "Sunday Service",
        "scenes": [
            {"line": "An African church service has no time limit. God has all day. So do we.", "clip": "call_response"},
            {"line": "Praise and worship alone: forty-five minutes. The sermon hasn't started yet.", "clip": "east_african"},
            {"line": "The pastor calls for testimonies. Thirty people stand up simultaneously.", "clip": "call_response"},
            {"line": "Someone testifies that God helped them find their keys. The whole church rejoices.", "clip": "this_is_15"},
            {"line": "The offering happens three times. Seed offering, special offering, thanksgiving offering.", "clip": "east_african"},
            {"line": "The sermon ends. The altar call begins. We could be here until evening. Plan ahead.", "clip": "call_response"},
            {"line": "But the jollof rice after service makes everything worth it. God is faithful.", "clip": "jollof_war"},
        ],
    },

    # 22
    {
        "slug": "22-the-side-hustle",
        "title": "The Side Hustle",
        "scenes": [
            {"line": "Every African has a main job. And a side hustle. And a side hustle for the side hustle.", "clip": "lagos_it"},
            {"line": "Accountant by day. Poultry farmer at weekends. Landlord when the moment is right.", "clip": "nairobi_tech"},
            {"line": "This isn't greed. It's a survival strategy. One that works remarkably well.", "clip": "lagos_it"},
            {"line": "Your colleague sells fabric from her car boot. The chairman bakes cakes to order.", "clip": "accra_market"},
            {"line": "The hustle doesn't sleep. Doesn't take holidays. The hustle sends the children to school.", "clip": "nairobi_tech"},
            {"line": "When someone asks what you do for a living, the answer takes five minutes.", "clip": "lagos_it"},
            {"line": "Multiple income streams. An African philosophy long before it was a business school quote.", "clip": "rwanda_calm"},
        ],
    },

    # 23
    {
        "slug": "23-the-landlord",
        "title": "The African Landlord",
        "scenes": [
            {"line": "The African landlord appears for exactly two occasions: rent day and when you're enjoying yourself.", "clip": "this_is_22"},
            {"line": "You're having a small gathering. He materialises. From nowhere. Like a spirit.", "clip": "auntie"},
            {"line": "He inspects the compound on Sunday mornings specifically. Why? Authority.", "clip": "this_is_22"},
            {"line": "Rent has gone up again. Reason: the house needs repainting. It hasn't been painted since 2011.", "clip": "stop_calling"},
            {"line": "He will fix nothing. But he will know if you fixed something without telling him.", "clip": "this_is_22"},
            {"line": "The landlord and the generator man are sometimes the same person. Maximum power.", "clip": "the_power"},
            {"line": "Saving to buy your own place isn't just ambition. It's a survival strategy. Keep saving.", "clip": "lagos_it"},
        ],
    },

    # 24
    {
        "slug": "24-lagos-traffic",
        "title": "Lagos Traffic",
        "scenes": [
            {"line": "Lagos traffic is a living thing. It breathes. It grows. It has bad days like a person.", "clip": "roundabout"},
            {"line": "You think you left early enough. Lagos thinks you left too early. Sit down.", "clip": "matatu"},
            {"line": "The gridlock will teach you patience that no university ever could.", "clip": "roundabout"},
            {"line": "Hawkers will sell you anything. Bread, phone chargers, mattresses. Actual mattresses.", "clip": "accra_market"},
            {"line": "You'll make a new friend in the car beside you. Share your life story. Then arrive.", "clip": "roundabout"},
            {"line": "Google Maps lies in Lagos. Google Maps has never lived here. Google Maps does not know.", "clip": "nairobi_tech"},
            {"line": "Three hours for a twenty-minute journey. Welcome to the commercial capital of Africa.", "clip": "lagos_it"},
        ],
    },

    # 25
    {
        "slug": "25-when-rain-falls",
        "title": "When Rain Falls in Africa",
        "scenes": [
            {"line": "When African rain decides to fall, it commits completely. No half measures.", "clip": "this_is_28"},
            {"line": "The road you knew yesterday has disappeared under water today.", "clip": "roundabout"},
            {"line": "The flood respects nobody. Not your good shoes. Not your dignity.", "clip": "this_is_28"},
            {"line": "Motorcycle taxis will still move. Only sensible people stop.", "clip": "matatu"},
            {"line": "In the chaos, someone will spot an opportunity. Canoe for hire. True story.", "clip": "this_is_28"},
            {"line": "After the rain, everything smells clean. The dust is gone. Africa is restored.", "clip": "mozambique"},
            {"line": "Africa and rain have a complicated relationship. But when the sun returns, all is forgiven.", "clip": "this_is_28"},
        ],
    },

    # 26
    {
        "slug": "26-suya-at-midnight",
        "title": "Suya at Midnight",
        "scenes": [
            {"line": "It's midnight. You're not hungry. Then you smell suya from three streets away.", "clip": "accra_market"},
            {"line": "Something happens in your brain immediately. You are now hungry. You are walking.", "clip": "dakar_flavour"},
            {"line": "The mallam fans the skewers. The smoke rises. A North Star for the hungry.", "clip": "accra_market"},
            {"line": "Suya with onion, tomato, and pepper. Wrapped in old newspaper. Perfect presentation.", "clip": "dakar_flavour"},
            {"line": "You buy a small portion. You eat it. You immediately buy more. You didn't plan this.", "clip": "accra_market"},
            {"line": "Diets exist. Midnight suya also exists. One of them always wins. You know which.", "clip": "dakar_flavour"},
            {"line": "No regrets. Only smoke, pepper, and satisfaction. African midnight therapy.", "clip": "accra_market"},
        ],
    },

    # 27
    {
        "slug": "27-the-pharmacist",
        "title": "The African Pharmacist",
        "scenes": [
            {"line": "In Africa, the pharmacist is the first doctor. The second doctor. Sometimes the only one.", "clip": "accra_market"},
            {"line": "You walk in. Describe your symptoms using hand gestures and personal theory.", "clip": "nairobi_tech"},
            {"line": "The pharmacist diagnoses you in forty-five seconds. No scan. No blood test. Just experience.", "clip": "accra_market"},
            {"line": "They'll give you something for malaria, something for the stomach, and vitamins. Just in case.", "clip": "the_water"},
            {"line": "You've also Googled your symptoms. This has confirmed your worst fears. Stop that.", "clip": "nairobi_tech"},
            {"line": "The prescription? Whatever worked for your neighbour last month. Close enough.", "clip": "accra_market"},
            {"line": "This system probably shouldn't work. But somehow, somehow... it does.", "clip": "nairobi_tech"},
        ],
    },

    # 28
    {
        "slug": "28-just-back-from-abroad",
        "title": "Just Back From Abroad",
        "scenes": [
            {"line": "Nothing prepares you for the person who just returned from abroad.", "clip": "if_youve"},
            {"line": "Three months in London and they've forgotten how to eat with their hands. Tragedy.", "clip": "accra_market"},
            {"line": "They complain about everything now. The heat. The traffic. The noise. The life.", "clip": "if_youve"},
            {"line": "Then watch them eat their mother's cooking. All of abroad forgotten in four bites.", "clip": "auntie"},
            {"line": "They will say 'back in the States' approximately every seven minutes for two weeks.", "clip": "if_youve"},
            {"line": "Then on day fifteen, they're sitting in traffic eating roasted plantain and laughing.", "clip": "accra_market"},
            {"line": "Africa has a way of pulling you back in. Every time. Without apology.", "clip": "this_is_40"},
        ],
    },

    # 29
    {
        "slug": "29-family-whatsapp",
        "title": "The Family WhatsApp Group",
        "scenes": [
            {"line": "The family WhatsApp group is a psychological experiment nobody volunteered for.", "clip": "stop_calling"},
            {"line": "The morning starts with a voice note from Uncle. It is fourteen minutes long. Fourteen.", "clip": "stop_calling"},
            {"line": "Someone posts a fake news article from 2016. Thirty people believe it. Twenty share it.", "clip": "nairobi_tech"},
            {"line": "The group goes silent for weeks. Then someone posts a photo and by morning there's a war.", "clip": "stop_calling"},
            {"line": "Auntie will call you because you didn't react to her birthday message in the group.", "clip": "auntie"},
            {"line": "You try to quietly leave the group. Your mother adds you back within thirty seconds.", "clip": "stop_calling"},
            {"line": "This group exhausts you. This group entertains you. This group is your family.", "clip": "auntie"},
        ],
    },

    # 30
    {
        "slug": "30-mobile-money",
        "title": "Mobile Money Changed Everything",
        "scenes": [
            {"line": "Before mobile money, sending money across Africa was an adventure story.", "clip": "nairobi_tech"},
            {"line": "Now your phone is the bank. Your thumb is the signature. Your face is the ID.", "clip": "rwanda_calm"},
            {"line": "M-Pesa in Kenya. MTN Mobile Money in Ghana. Opay in Nigeria. It's everywhere now.", "clip": "nairobi_tech"},
            {"line": "Your mother in the village receives money before you've finished sending it. Magic.", "clip": "rwanda_calm"},
            {"line": "Mobile money agents on every corner. Every single corner. Better than any ATM.", "clip": "accra_market"},
            {"line": "Fintech companies from Silicon Valley are still studying what Africa already solved.", "clip": "nairobi_tech"},
            {"line": "The future of money looks like Africa. And Africa built it. No need to wait.", "clip": "rwanda_calm"},
        ],
    },

    # 31
    {
        "slug": "31-village-elder",
        "title": "The Village Elder",
        "scenes": [
            {"line": "The village elder doesn't need a LinkedIn title. The community knows exactly who he is.", "clip": "east_african"},
            {"line": "He's seen everything. Every generation. Every mistake. He remembers all of them.", "clip": "africa_the"},
            {"line": "When he speaks, everyone goes quiet. Even the people on their phones put them down.", "clip": "east_african"},
            {"line": "He'll settle a dispute that the courts have been handling for three years. Before tea.", "clip": "africa_20"},
            {"line": "His proverbs can be cryptic. But the meaning always lands. When you're ready to hear it.", "clip": "east_african"},
            {"line": "Young people rush to Google. The elder already knows. He's waiting to be asked.", "clip": "africa_the"},
            {"line": "Wisdom needs no charging cable. It accumulates. Slowly. Over years. Respect it.", "clip": "east_african"},
        ],
    },

    # 32
    {
        "slug": "32-african-proverbs",
        "title": "African Proverbs Hit Different",
        "scenes": [
            {"line": "If you want to go fast, go alone. If you want to go far, go together. Ancient wisdom.", "clip": "africa_the"},
            {"line": "The axe forgets. But the tree remembers. Someone's auntie lives by this proverb.", "clip": "auntie"},
            {"line": "Rain does not fall on one man's roof alone. This is Cameroonian. And it is correct.", "clip": "east_african"},
            {"line": "When the music changes, so does the dance. DJ, please play something else.", "clip": "amapiano"},
            {"line": "However long the night, the dawn will break. Someone put this on their electricity bill.", "clip": "the_power"},
            {"line": "The child who is not embraced by the village will burn it down to feel its warmth.", "clip": "africa_20"},
            {"line": "African proverbs carry centuries of data. In twelve words. No PhD required.", "clip": "africas_real"},
        ],
    },

    # 33
    {
        "slug": "33-naija-vs-ghana",
        "title": "Nigeria vs Ghana",
        "scenes": [
            {"line": "Nigeria and Ghana argue about everything. Everything. It's tradition now.", "clip": "jollof_war"},
            {"line": "Jollof rice. Music. Football. English pronunciation. Kelewele versus puff puff.", "clip": "accra_market"},
            {"line": "Nigerians say Ghanaians are too slow. Ghanaians say Nigerians are too loud. Both correct.", "clip": "jollof_war"},
            {"line": "Then the Super Eagles play the Black Stars. The entire friendship goes on hold.", "clip": "this_is_15"},
            {"line": "After the match, both sides argue about which referee was biased. Always.", "clip": "call_response"},
            {"line": "Put Nigerians and Ghanaians in a room with any other nationality and watch them become brothers.", "clip": "accra_market"},
            {"line": "The rivalry is just love with sharp edges. Same family. Different jollof.", "clip": "jollof_war"},
        ],
    },

    # 34
    {
        "slug": "34-night-market",
        "title": "The Night Market",
        "scenes": [
            {"line": "When the sun goes down, a different Africa comes alive. A very different kind of alive.", "clip": "amapiano"},
            {"line": "The night market opens. The generator hums. The lanterns start.", "clip": "accra_market"},
            {"line": "Street food that doesn't exist in daytime appears from nowhere. Fried yam. Corn. Akara.", "clip": "dakar_flavour"},
            {"line": "Everyone relaxes. The hustle of the day quiets down. Night conversation is different.", "clip": "accra_market"},
            {"line": "Deals are made here that never happen in offices. Relationships built over suya and cola.", "clip": "dakar_flavour"},
            {"line": "The children who should be asleep are running around like the night belongs to them.", "clip": "accra_market"},
            {"line": "It does belong to them. Every African night market belongs to everyone. That's the rule.", "clip": "amapiano"},
        ],
    },

    # 35
    {
        "slug": "35-african-university",
        "title": "African University Life",
        "scenes": [
            {"line": "The African university student carries a textbook they won't open until the night before the exam.", "clip": "nairobi_tech"},
            {"line": "The lecture hall seats two hundred. Three hundred and forty students are inside.", "clip": "call_response"},
            {"line": "The union goes on strike. The university closes. Four months of nothing. Then it resumes.", "clip": "lagos_it"},
            {"line": "The canteen food is a unique experience. You eat it. You complain. You return tomorrow.", "clip": "accra_market"},
            {"line": "The night before the exam: everyone suddenly becomes best friends sharing notes and prayers.", "clip": "nairobi_tech"},
            {"line": "The invigilator looks for cheating. The students look for opportunities. Balance of power.", "clip": "call_response"},
            {"line": "But graduates of African universities are sharp. They built resilience no system can teach.", "clip": "rwanda_calm"},
        ],
    },

    # 36
    {
        "slug": "36-street-food-sacred",
        "title": "Street Food Is Sacred",
        "scenes": [
            {"line": "The best food in Africa doesn't come from restaurants. It comes from the roadside. Always.", "clip": "accra_market"},
            {"line": "The aunty with the big pot behind the kiosk. She's been there since before you were born.", "clip": "dakar_flavour"},
            {"line": "Her menu is whatever she cooked today. You don't like it? Find another aunty.", "clip": "accra_market"},
            {"line": "Plastic chairs. Enamel plates. Zinc roof. Fine dining, African edition.", "clip": "dakar_flavour"},
            {"line": "You won't know what the hygiene certificate says. You won't ask. Trust the taste.", "clip": "accra_market"},
            {"line": "Tourists are afraid. Locals eat with total confidence. The locals know something.", "clip": "dakar_flavour"},
            {"line": "Street food is the soul of the city. Protect the aunty with the big pot. She is culture.", "clip": "accra_market"},
        ],
    },

    # 37
    {
        "slug": "37-african-fashion",
        "title": "African Fashion Is Hard",
        "scenes": [
            {"line": "African fashion doesn't follow trends. African fashion IS the trend. Know the difference.", "clip": "the_hair"},
            {"line": "The Ankara fabric your mother used as a bedsheet in 1994 is a fashion statement today.", "clip": "braids"},
            {"line": "The tailor. The most important relationship in any African life. Guard it carefully.", "clip": "the_hair"},
            {"line": "You give the tailor your inspiration picture. What you get back is an interpretation. Unique.", "clip": "braids"},
            {"line": "But when it works — when the tailor nails it — you walk into that party like you own it.", "clip": "the_hair"},
            {"line": "Beads, gele, agbada, kente. Every fabric carries a story. Every colour carries meaning.", "clip": "braids"},
            {"line": "Paris talks about the runway. Africa has been on the runway since before it had a name.", "clip": "the_hair"},
        ],
    },

    # 38
    {
        "slug": "38-the-beach",
        "title": "African Beach Life",
        "scenes": [
            {"line": "Africa has more coastline than most people know. And the beaches hit differently.", "clip": "mozambique"},
            {"line": "The water is warm. The sand is perfect. The coconut vendor was waiting for you specifically.", "clip": "mozambique"},
            {"line": "Beach sellers will offer you everything. Sunglasses, drum lessons, boat rides, destiny.", "clip": "dakar_flavour"},
            {"line": "An African beach sunset is a free experience. No filter needed. No photographer required.", "clip": "mozambique"},
            {"line": "The ocean washing this shore has been doing so for ten thousand years. That's context.", "clip": "nile"},
            {"line": "From Dakar to Mombasa, Cape Town to Lagos. All of it beautiful. All of it home.", "clip": "mozambique"},
            {"line": "Sit down. Breathe. The Indian Ocean is patient. She will wait for you.", "clip": "mozambique"},
        ],
    },

    # 39
    {
        "slug": "39-african-funeral",
        "title": "African Funeral: A Celebration",
        "scenes": [
            {"line": "If you attend an African funeral expecting only sadness, you've come to the wrong event.", "clip": "east_african"},
            {"line": "The burial will happen. The grief will be real. Then the reception starts.", "clip": "call_response"},
            {"line": "They cooked enough food to feed a small nation. The deceased would have wanted this.", "clip": "accra_market"},
            {"line": "In Ghana, the pallbearers dance with the coffin. The whole world knows this now.", "clip": "dakar_flavour"},
            {"line": "Aunties look stunning. Uncles are telling jokes. The departed would also be laughing.", "clip": "east_african"},
            {"line": "Life is short. The celebration must match the grief. This is African logic. Sound logic.", "clip": "call_response"},
            {"line": "We mourn loudly. We celebrate loudly. We love loudly. This is Africa.", "clip": "africa_the"},
        ],
    },

    # 40
    {
        "slug": "40-braai-nation",
        "title": "The Braai",
        "scenes": [
            {"line": "South Africa has one national language that everyone understands. The language of braai.", "clip": "braai"},
            {"line": "The braai master is the chief. Nobody questions his timing. Nobody questions his fire.", "clip": "braai"},
            {"line": "He'll tell you the meat isn't ready. You will wait. When it is, you will understand.", "clip": "braai"},
            {"line": "Boerewors, chops, chicken, corn. All of them speaking together on the grid. Beautiful.", "clip": "braai"},
            {"line": "Beer opens. Stories start. Old arguments, new endings, same conclusion: another braai.", "clip": "cape_town"},
            {"line": "The braai doesn't end when the food is done. It ends when someone has work tomorrow.", "clip": "braai"},
            {"line": "This is a South African institution. Protected. Sacred. Blazing hot. Beautiful.", "clip": "cape_town"},
        ],
    },

    # 41
    {
        "slug": "41-east-african-food",
        "title": "East African Food Is Underrated",
        "scenes": [
            {"line": "The whole world argues about who has the best food. East Africa doesn't argue.", "clip": "east_african"},
            {"line": "Injera from Ethiopia. Flat, sour, perfect. The fork is not invited to this meal.", "clip": "addis_ababa"},
            {"line": "Ugali from Kenya. Ugali makes no apologies. You eat it with everything or nothing.", "clip": "nairobi_tech"},
            {"line": "Nyama choma. Roasted meat, eaten with bare hands, beside a river, at sunset. Philosophy.", "clip": "east_african"},
            {"line": "Pilau, biriyani, samosa. East Africa has had Indian Ocean seasoning for centuries.", "clip": "mozambique"},
            {"line": "The food is quiet. No marketing. No hype. Just flavour that speaks entirely for itself.", "clip": "east_african"},
            {"line": "East African food doesn't beg for recognition. The recognition will come. Be patient.", "clip": "addis_ababa"},
        ],
    },

    # 42
    {
        "slug": "42-the-roundabout",
        "title": "The African Roundabout",
        "scenes": [
            {"line": "The roundabout is the closest thing Africa has to organised chaos. Emphasis on chaos.", "clip": "roundabout"},
            {"line": "In theory, you yield to traffic already in the roundabout. In practice, everyone is in it now.", "clip": "roundabout"},
            {"line": "Eye contact is critical. One blink means you yield. No blink means you go through.", "clip": "matatu"},
            {"line": "The bus driver enters from an angle that doesn't appear on any map. This is talent.", "clip": "roundabout"},
            {"line": "The commercial driver does a U-turn inside the roundabout. Confidence is his only gear.", "clip": "matatu"},
            {"line": "Somehow, nobody dies. Somehow, traffic flows. Africa finds a way. It always does.", "clip": "roundabout"},
            {"line": "The roundabout is a metaphor for African governance. Everyone moving. Nobody yielding.", "clip": "lagos_it"},
        ],
    },

    # 43
    {
        "slug": "43-accra-market-day",
        "title": "Accra Market Day",
        "scenes": [
            {"line": "Makola Market in Accra is one of the great wonders of the trading world.", "clip": "accra_market"},
            {"line": "The market women know exchange rates, commodity prices, and your grandmother's name.", "clip": "accra_market"},
            {"line": "Everything is for sale. You just need to know where to look. And who to ask.", "clip": "dakar_flavour"},
            {"line": "Colour, noise, scent, fabric, shouts, laughter, bargaining. All at once. Always.", "clip": "accra_market"},
            {"line": "These women run this economy. No spreadsheet. No MBA. No Excel. Only results.", "clip": "dakar_flavour"},
            {"line": "Try to rush through Makola. Makola will humble you. Makola has all the time in the world.", "clip": "accra_market"},
            {"line": "This market was here long before the shopping mall. It will be here long after.", "clip": "dakar_flavour"},
        ],
    },

    # 44
    {
        "slug": "44-dakar-flavour",
        "title": "Dakar, Senegal",
        "scenes": [
            {"line": "Dakar is the city that wakes up beautiful and goes to sleep even more so.", "clip": "dakar_flavour"},
            {"line": "The Atlantic Ocean is on three sides. Dakar has no choice but to be dramatic.", "clip": "mozambique"},
            {"line": "Thieboudienne, the national dish, settles arguments. Ghana's jollof, please sit down.", "clip": "dakar_flavour"},
            {"line": "Teranga is the Wolof word for hospitality. Senegal practises it daily. Effortlessly.", "clip": "dakar_flavour"},
            {"line": "The wrestling tradition draws crowds larger than most concerts anywhere in the world.", "clip": "call_response"},
            {"line": "Dakar fashion. Dakar music. Dakar art. West Africa expressing itself at full volume.", "clip": "dakar_flavour"},
            {"line": "If you don't visit Dakar, the city doesn't lose. You do. Think about that.", "clip": "dakar_flavour"},
        ],
    },

    # 45
    {
        "slug": "45-rwanda-rising",
        "title": "Rwanda: The Come-Up",
        "scenes": [
            {"line": "Kigali, Rwanda. The cleanest city on the continent. No, seriously. Go and check.", "clip": "rwanda_calm"},
            {"line": "Plastic bags are banned. Littering doesn't happen here. The consequences are serious.", "clip": "rwanda_calm"},
            {"line": "The gorilla trekking, the hills, the thousand hills that gave this country its name.", "clip": "africa_the"},
            {"line": "Fastest internet in Africa. Forty percent women in parliament. It happened here first.", "clip": "rwanda_calm"},
            {"line": "From heartbreak so profound it challenged human understanding, Rwanda chose to build.", "clip": "africa_20"},
            {"line": "Umuganda. One Saturday a month, the entire country cleans together. Together.", "clip": "rwanda_calm"},
            {"line": "Rwanda doesn't ask for pity. Rwanda asks for partnership. Very different request. Note it.", "clip": "rwanda_calm"},
        ],
    },

    # 46
    {
        "slug": "46-the-nile",
        "title": "The Nile Never Lies",
        "scenes": [
            {"line": "The Nile has been flowing since before humans agreed on anything. It's still flowing.", "clip": "nile"},
            {"line": "The longest river on earth, possibly. Its source is still debated after six thousand years.", "clip": "nile"},
            {"line": "Egypt built civilisation beside it. Sudan, Ethiopia, Uganda, Rwanda — all drinking from the same source.", "clip": "africa_the"},
            {"line": "Cleopatra swam this water. Ancient traders paddled it. The river doesn't care who.", "clip": "nile"},
            {"line": "Now dam politics on the Nile. Ethiopia's Grand Renaissance Dam. Egypt is worried.", "clip": "africa_20"},
            {"line": "This river has watched empires rise and fall. Your dispute is a small thing to the Nile.", "clip": "nile"},
            {"line": "The Nile is patient. The Nile always wins. The Nile will still be here. Relax.", "clip": "africas_real"},
        ],
    },

    # 47
    {
        "slug": "47-sahara-scale",
        "title": "The Sahara Is Not a Joke",
        "scenes": [
            {"line": "The Sahara Desert is the size of the United States of America. Let that land.", "clip": "sahara"},
            {"line": "Not the small USA in your imagination. The actual USA. The whole thing. Plus extra.", "clip": "sahara"},
            {"line": "Nine million square kilometres of sand, rock, and absolute, total silence.", "clip": "africa_the"},
            {"line": "Surface temperatures reaching seventy degrees Celsius in summer. Please respect this.", "clip": "sahara"},
            {"line": "But life exists here. Tuareg people have been crossing this desert for three thousand years.", "clip": "africa_20"},
            {"line": "The oasis towns, the camel routes, the ancient salt trade. Civilisation inside the sand.", "clip": "sahara"},
            {"line": "The Sahara is the largest hot desert on earth. Africa contains it like it's nothing.", "clip": "africas_real"},
        ],
    },

    # 48
    {
        "slug": "48-mozambique-ocean",
        "title": "Mozambique and the Ocean",
        "scenes": [
            {"line": "The Indian Ocean bordering Mozambique is the most underrated body of water on earth.", "clip": "mozambique"},
            {"line": "Crystal clear. Warm. Coral reefs and dugongs and whale sharks living peacefully together.", "clip": "mozambique"},
            {"line": "The Bazaruto Archipelago. Places that make Instagram look like a rough draft.", "clip": "mozambique"},
            {"line": "The Portuguese left behind a language, some architecture, and some genuinely good bread.", "clip": "dakar_flavour"},
            {"line": "But the ocean was here before them and continues after. The ocean doesn't require a visa.", "clip": "mozambique"},
            {"line": "Piri piri prawns on the beach. Fresh from the water. Beside the water. This is correct living.", "clip": "mozambique"},
            {"line": "Mozambique is still waking up to its own beauty. The ocean has always known. Since the beginning.", "clip": "mozambique"},
        ],
    },

    # 49
    {
        "slug": "49-addis-ababa",
        "title": "Addis Ababa: The Capital",
        "scenes": [
            {"line": "Addis Ababa. Capital of Ethiopia. Diplomatic capital of the entire African continent.", "clip": "addis_ababa"},
            {"line": "The African Union headquarters is here. Fifty-five nations. One building. In Addis.", "clip": "africa_the"},
            {"line": "The Ethiopian coffee ceremony is the original coffee culture. Before your hipster café opened.", "clip": "addis_ababa"},
            {"line": "Three rounds of coffee, minimum. To leave before three rounds is an insult. Plan accordingly.", "clip": "east_african"},
            {"line": "Injera, tibs, kitfo, doro wat. Ethiopian food builds community. You eat from the same plate.", "clip": "addis_ababa"},
            {"line": "Addis sits at 2,400 metres altitude. The air is thin. The city is extraordinarily lively.", "clip": "africa_20"},
            {"line": "Ethiopia was never fully colonised. And Addis Ababa stands as living proof of exactly that.", "clip": "addis_ababa"},
        ],
    },

    # 50
    {
        "slug": "50-this-is-africa",
        "title": "This Is Africa",
        "scenes": [
            {"line": "This is Africa. Fifty-four countries. None of them the same. Not even close.", "clip": "this_is_40"},
            {"line": "One point four billion people. Every one of them with a different story. A different flavour.", "clip": "africas_real"},
            {"line": "The continent the rest of the world has been telling stories about, without ever asking.", "clip": "africa_the"},
            {"line": "But Africa is telling her own story now. Loud, sharp, funny, true, complex, and beautiful.", "clip": "this_is_40"},
            {"line": "The tech, the music, the food, the fashion, the wisdom. All of it is being exported now.", "clip": "africa_20"},
            {"line": "You've been counting Africa out for a long time. Africa has never once counted herself out.", "clip": "africas_real"},
            {"line": "This is Africa. The continent that wakes up every morning and chooses to be extraordinary.", "clip": "this_is_40"},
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


def apply_atempo(path: Path, speed: float) -> None:
    if abs(speed - 1.0) < 0.02:
        return
    filters = []
    s = speed
    while s > 2.0:
        filters.append("atempo=2.0")
        s /= 2.0
    while s < 0.5:
        filters.append("atempo=0.5")
        s /= 0.5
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
    lines = []
    for i, sc in enumerate(scenes_timed, 1):
        lines += [str(i), f"{srt_timestamp(sc['start'])} --> {srt_timestamp(sc['end'])}", sc["line"], ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def mux(video: Path, audio: Path, srt: Path | None, out: Path) -> None:
    cmd = ["ffmpeg", "-y", "-i", str(video), "-i", str(audio)]
    if srt and srt.exists():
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

    # 1 ── TTS ────────────────────────────────────────────────────────────────
    log("  Generating TTS narration...")
    audio_paths: list[Path] = []
    for i, scene in enumerate(scenes):
        ap = work_dir / f"audio_{i:02}.mp3"
        make_tts(client, scene["line"], ap)
        audio_paths.append(ap)

    # 2 ── Durations ───────────────────────────────────────────────────────────
    durations = [ffprobe_duration(p) for p in audio_paths]
    total_tts = sum(durations)
    gap = 0.3
    log(f"  TTS total: {total_tts:.1f}s  (+{gap*len(scenes):.1f}s gaps = {total_tts + gap*len(scenes):.1f}s)")

    # 3 ── Trim clips ──────────────────────────────────────────────────────────
    log("  Trimming clips...")
    video_segs: list[Path] = []
    audio_segs: list[Path] = []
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

    # 4 ── Concat ──────────────────────────────────────────────────────────────
    log("  Concatenating...")
    raw_video = work_dir / "raw_video.mp4"
    raw_audio = work_dir / "raw_audio.mp3"
    concat_files(video_segs, raw_video, label="concat_v")
    concat_files(audio_segs, raw_audio, label="concat_a")

    # 5 ── SRT ─────────────────────────────────────────────────────────────────
    srt_path = work_dir / "subs.srt"
    t = 0.0
    scenes_timed = []
    for scene, dur in zip(scenes, durations):
        scenes_timed.append({"line": scene["line"], "start": t, "end": t + dur})
        t += dur + gap
    write_srt(scenes_timed, srt_path)

    # 6 ── Mux ─────────────────────────────────────────────────────────────────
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

    log("=== Africa Comedy Videos (English) — 50 × ~35s ===")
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
