#!/usr/bin/env python3
"""
atb_setup.py

Organises the VEO portrait clips into 20 themed subfolders for Africa The Brave.
Each subfolder = one video, with clips chosen to match that specific topic.
Run this once before atb_batch.sh.
"""

import shutil
from pathlib import Path

SOURCE = Path(__file__).parent / "input_videos" / "africa-the-brave"
DEST   = Path(__file__).parent / "input_videos"

# 20 videos: each entry is (folder-slug, [clip-name-substrings])
# Substrings are matched against filenames (case-insensitive)
VIDEOS = [
    ("atb-01-lagos", [
        "Aerial_view_Lagos", "Nollywood_film_production", "National_Arts_Theatre",
        "Abuja_skyline_Nigeria", "Nigerian_Afrobeats_concert", "Makoko_slum_on",
    ]),
    ("atb-02-ghana-extra", [
        "Ghanaian_fantasy_coffins", "Artisans_stamping_Adinkra", "Weaver_creating_Kente",
        "Accra_Arts_Centre", "Manhyia_Palace_Ashanti", "Ghanaian_Year_of",
    ]),
    ("atb-03-morocco", [
        "Leather_tanneries_dyeing", "Moroccan_riad_courtyard", "Jemaa_el-Fna_square",
        "Bahia_Palace_Marrakech", "Todra_Gorge_Morocco", "Moroccan_artisan_shaping",
    ]),
    ("atb-04-rwanda-future", [
        "Kigali_Genocide_Memorial", "Rwanda_electric_mobility", "Kigali_Convention_Centre",
        "Rwandan_women_weaving", "Umuganda_community_work", "Presidential_Library_futuristic",
    ]),
    ("atb-05-slave-castles", [
        "Cape_Coast_Castle", "Elmina_Castle_Ghana", "Slave_history_museum",
        "W.E.B._Du_Bois", "Schoolchildren_walking_on", "Fishermen_walking_across",
    ]),
    ("atb-06-wildlife-surprise", [
        "Gorillas_in_dense", "Humpback_whales_breaching", "Snow-capped_peaks_High",
        "Golden_monkeys_trekking", "Forest_elephants_moving", "Hikers_climbing_Mount",
    ]),
    ("atb-07-jollof-war", [
        "Nigerian_jollof_rice", "Accra_nightlife_in", "Accra_Independence_Square",
        "Ghanaian_band_performing", "Ghanaians_relaxing_on", "Kumasi_Central_Market",
    ]),
    ("atb-08-nzulezu-stilt-village", [
        "Nzulezu_stilt_village", "Boti_Falls_twin", "Wli_Waterfalls_Ghana",
        "Lake_Volta_Ghana", "Busua_Beach_Ghana", "Larabanga_Mosque_Ghana",
    ]),
    ("atb-09-ancient-cities", [
        "Benin_City_Walls", "Kano_city_Emir", "Sukur_Cultural_Landscape",
        "Osun-Osogbo_Sacred_Grove", "Gurunsi_painted_mud", "Tinapa_Business_Leisure",
    ]),
    ("atb-10-mozambique", [
        "Mozambique_Island_historic", "Pemba_Bay_Mozambique", "Archipelago_northern_Mozambique",
        "Mozambican_seafood_dinner", "Fort_S", "Makonde_carvers_carving",
    ]),
    ("atb-11-festivals", [
        "Durbar_festival_cavalry", "Igbo_women_dance", "Gelede_festival_masquerade",
        "Rwandan_dancers_performing", "Mozambique_marrabenta_music", "Moroccan_musicians_performing",
    ]),
    ("atb-12-nightlife", [
        "Accra_Arts_Centre", "Kigali_city_skyline", "Maputo_city_streets",
        "Rwanda_team_playing", "Children_playing_football", "Ghanaian_farmer_harvesting",
    ]),
    ("atb-13-gap-year", [
        "Presidential_Library_futuristic", "Cable_car_over", "Rwanda_electric_mobility",
        "Kigali_Convention_Centre", "Maputo_Iron_House", "Rwandan_farmers_harvesting",
    ]),
    ("atb-14-morocco-history", [
        "Roman_ruins_Volubilis", "Walled_medieval_city", "Blue_streets_and",
        "Koutoubia_Mosque_minaret", "Draa_Valley_aerial", "Aerial_view_Fes",
    ]),
    ("atb-15-milky-way", [
        "Milky_Way_above", "Gorilla_family_in", "Canoe_gliding_through",
        "Elephants_bathing_in", "Musanze_Caves_illuminated", "Nyungwe_Forest_National",
    ]),
    ("atb-16-makonde-craft", [
        "Makonde_carvers_carving", "Mozambican_women_carrying", "Inhambane_city_Mozambique",
        "Beira_port_city", "Cahora_Bassa_Dam", "Zambezi_River_delta",
    ]),
    ("atb-17-nigeria-history", [
        "Benin_City_Walls", "Zuma_Rock_Nigeria", "Tourists_climbing_Olumo",
        "Ikogosi_Warm_Springs", "Butare_National_Museum", "Ankara_fabric_market",
    ]),
    ("atb-18-argungu-fishing", [
        "Argungu_Fishing_Festival", "Blue_fishing_boats", "Dhow_sailing_boat",
        "Divers_swimming_with", "Islands_turquoise_ocean", "Gisenyi_beach_town",
    ]),
    ("atb-19-kigali-clean", [
        "Kigali_city_skyline", "Rwandan_village_women", "Endless_green_hills",
        "Rusumo_Falls_on", "Tea_pickers_in", "Ranger_tracking_gorillas",
    ]),
    ("atb-20-pan-africa", [
        "Man_riding_camel", "Elephants_walking_across", "Surfers_riding_waves",
        "Zebras_buffalo_giraffes", "Lions_resting_in", "Tourists_sitting_on",
    ]),
]


def find_clip(source: Path, substring: str) -> Path | None:
    for f in source.glob("*.mp4"):
        if substring.lower() in f.name.lower():
            return f
    return None


def main():
    all_clips = list(SOURCE.glob("*.mp4"))
    print(f"Source clips available: {len(all_clips)}")

    used: set[str] = set()

    for slug, clip_names in VIDEOS:
        dest_dir = DEST / slug
        dest_dir.mkdir(parents=True, exist_ok=True)

        copied = 0
        for name in clip_names:
            clip = find_clip(SOURCE, name)
            if clip is None:
                print(f"  [{slug}] WARNING: no clip found for '{name}'")
                continue
            if clip.name in used:
                print(f"  [{slug}] SKIP (already used): {clip.name}")
                continue
            dest = dest_dir / clip.name
            if not dest.exists():
                shutil.copy2(clip, dest)
            used.add(clip.name)
            copied += 1

        print(f"[{slug}] {copied} clips ready")

    unused = [f.name for f in all_clips if f.name not in used]
    print(f"\nUnused clips: {len(unused)}")
    for u in unused:
        print(f"  {u}")


if __name__ == "__main__":
    main()
