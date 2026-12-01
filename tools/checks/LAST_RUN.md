# 점검 결과 (2026-12-01 23:36, 103개 중 95개 통과, 394초)

`tools/checks/run_all.py`가 씀. PASS는 끝까지 돌았다는 뜻 — 숫자는 마지막 줄을 읽을 것.

| 점검 | 결과 | 마지막 줄 | 오류 |
|---|---|---|---|
| check_8dirs | PASS | ok [5, 5, 5, 5, 5, 5, 5, 5] |  |
| check_abc | PASS | [new] C  grabbed: yes, could walk while held: False, roll frees: True |  |
| check_aim | PASS | holding 1 s: stamina 100 ready 1.0 |  |
| check_aim3d | PASS | ok |  |
| check_aim_weapons | PASS | ok |  |
| check_ammo_balance | PASS | RESULT: FAIL start, torso, torso hip |  |
| check_ammo_ui | PASS | check_ammo_ui: OK |  |
| check_arena | PASS | ok |  |
| check_bag | PASS | game runs ok |  |
| check_bag2 | PASS | ok |  |
| check_bag3 | PASS | ok |  |
| check_behind | PASS | NOTICE_NEAR 90 SIGHT_RANGE 250 |  |
| check_bench_text | PASS | OK bench text |  |
| check_body3d | PASS | ok |  |
| check_cancel | PASS | heavy hit-stop 0.09 |  |
| check_carry | PASS | ok |  |
| check_combat | PASS | crawler False: pose chop, killed False |  |
| check_counter_blow | PASS | COUNTER_STAGGER 1.56 |  |
| check_daylight | PASS | ok |  |
| check_default_hero | FAIL | AssertionError | AssertionError |
| check_defense | PASS | ok |  |
| check_detect_rules | PASS | 감지 규칙 OK |  |
| check_dev | PASS | ok |  |
| check_director | PASS | ok |  |
| check_director2 | PASS | ok |  |
| check_dirlook | PASS | ok |  |
| check_dodge | PASS | ok |  |
| check_f5 | PASS | ok |  |
| check_f6 | PASS | ok |  |
| check_f6_live | PASS | ok |  |
| check_facing | FAIL | AssertionError: {'name': '권총', 'style': 'stab', 'pose': 'stab', 'sprite': 'pistol', 'time': 0.39, 'hit': 0.065, 'cooldown': 0.22, 'lunge': 0.0, 'cells | AssertionError: {'name': '권총', 'style': 'stab', 'pose': 'stab', 'sprite': 'pistol', 'time': 0.39, 'hit': 0.065, 'cooldow |
| check_feel | PASS | ok |  |
| check_fence | PASS | ok |  |
| check_gap | PASS | shove early in the warning: {'windup': 40} / |  |
| check_growth | FAIL | AssertionError: ['레이저 3단계 퍼짐 6.00→6.00px'] | AssertionError: ['레이저 3단계 퍼짐 6.00→6.00px'] |
| check_gun_cards | FAIL | AssertionError: ['긴 총열 사거리 630→[882, 1008, 1134] (손질 +2: 630)', '소음기 총소리 400→400, 사거리 630→630', '긴 총열 사거리 x1.4 (630), 퍼짐 6.0→6.00, 조준 안정 0.35→0.350초', | AssertionError: ['긴 총열 사거리 630→[882, 1008, 1134] (손질 +2: 630)', '소음기 총소리 400→400, 사거리 630→630', '긴 총열 사거리 x1.4 (630), 퍼짐 |
| check_gun_icons | PASS | OK gun icons |  |
| check_head_rate | PASS | check_head_rate: OK |  |
| check_hearing_spawn | PASS | OK |  |
| check_hit_fx | PASS | ok |  |
| check_hud_bible | PASS | ok |  |
| check_identity | PASS | axe      noise - / torso -> health 23, flinch / quick head -> 23 |  |
| check_inv | PASS | ok |  |
| check_jolt | PASS | ok |  |
| check_juice_pack | FAIL | check_juice_pack: 2 BAD: ['총 튐: 바뀐 화면 픽셀 2840개, 총구 쪽 0.36 (x -25..+25px), 뒤로 1 원화px = 1.5 캔버스px', '0발 클릭: 틱 True, 총 흔들림 0 원화px, 0.12s'] |  |
| check_keypose | PASS | ok |  |
| check_map | PASS | stuck: 1 |  |
| check_mixed | PASS | crawl speed 12.6 px/s |  |
| check_mood | PASS | ok |  |
| check_muffled | PASS | where the infected goes vs the real spot (min / avg / max px): {'behind the car': (0, 0, 0), 'in the open': (0, 0, 0)} |  |
| check_music | PASS | 모두 통과 |  |
| check_mutation_trial | FAIL | AssertionError: ['카드 빼면 몸통 4발로 돌아옴'] | AssertionError: ['카드 빼면 몸통 4발로 돌아옴'] |
| check_nolegs | PASS | ok |  |
| check_paperdoll | PASS | ok |  |
| check_perf_corpses | PASS | alive 120 bodies 30 stains 708 cases 50 / frame avg 11.7 ms, p95 22.2 ms, max 28.1 ms (update avg 3.4) over 600 frames |  |
| check_perf_hud | PASS | PASS |  |
| check_perf_zombies | PASS | 저장 C:\Users\doboh\Desktop\Universitiy\2026 - 2\2D 겜플\2D_Game_Project\docs\plans\2026-11-28_좀비_성능측정.json |  |
| check_pick | PASS | ok |  |
| check_pistol | PASS | fire frame caught: False |  |
| check_pistol_flow | PASS | {"checks": ["normal walk uses all four full-body keys", "stationary raise reaches planted A-like aim", "aimed movement uses short-step keys, then sett |  |
| check_pistol_gait | PASS | {"checks": ["all 8 normal walking phases selected by actual displacement", "all 8 aim-walk phases and raised stationary aim reachable", "real moving r |  |
| check_pistol_identity | PASS | {"checks": ["26 upright base/refined pose assets share identical 10x9 head pixels without resampling; rows32+ unchanged", "both F10 branches actually  |  |
| check_pistol_recoil | FAIL | AssertionError: [(0.0, 0), (0.017, 0), (0.033, 0), (0.05, 0), (0.067, 0), (0.083, 0), (0.1, 0), (0.117, 0)] | AssertionError: [(0.0, 0), (0.017, 0), (0.033, 0), (0.05, 0), (0.067, 0), (0.083, 0), (0.1, 0), (0.117, 0)] |
| check_pistol_refinement | PASS | {"checks": ["four AI swing-leg edits extend lower; original upper body and planted boots stay pixel-identical", "refined D disables distance audio; on |  |
| check_pz2 | PASS | ok |  |
| check_range | PASS | axe: range 45px / marked at the edge -> hit (shown torso) / outside range -> not hit / blow 1.01s + rest 0.35s (느림) |  |
| check_real | PASS | ok |  |
| check_redjacket_motion | PASS | ["all six walk frames during real movement", "idle does not advance walking distance", "blocked wall movement does not cycle feet", "quick cut: real d |  |
| check_reel | PASS | shoved idle, hero gone -> idle no crash |  |
| check_rings | PASS | ok |  |
| check_roll8 | PASS | ok |  |
| check_roll_chain | PASS | gap between rolls (s): [0.066] / rolls: 2 / dust puffs at starts: 2 / moved 417 px (walking adds the rest) |  |
| check_roll_charges | PASS | ok |  |
| check_roll_ease | PASS | ease (1.6, 0.4) 144fps: distance 72.8px, half the time 47.0px (65%) |  |
| check_rush | PASS | 2.77s windup  rush 0.00 speed 0 |  |
| check_samurai | PASS | ok [5, 5, 5, 5, 5, 5, 5, 5] |  |
| check_seeing | PASS | ok |  |
| check_senses | PASS | windup_behind  old: None     new: None |  |
| check_shadow_match | PASS | ok |  |
| check_shadow_match_13 | PASS | ok |  |
| check_shadow_match_22 | PASS | ok |  |
| check_shot_feel_ab | FAIL | AssertionError: ['A z2 day R: 반동만', 'A z2 day L: 반동만', 'A z2 night R: 반동만', 'A z2 night L: 반동만', 'A z3 day R: 반동만', 'A z3 day L: 반동만', 'A z3 night R:  | AssertionError: ['A z2 day R: 반동만', 'A z2 day L: 반동만', 'A z2 night R: 반동만', 'A z2 night L: 반동만', 'A z3 day R: 반동만', 'A z |
| check_shove_crawler | PASS | draw ok |  |
| check_slider | PASS | ok |  |
| check_sneak8 | PASS | ok |  |
| check_sound_dynamics | PASS | BAD 0 |  |
| check_spawn | PASS | after a slash: next arrival 8.02s later, target (877, 245) (hero at 120,120) |  |
| check_spitter | PASS | OK |  |
| check_spitter_mix | PASS | PASS |  |
| check_spot | PASS | 살금 {30: True, 95: True, 135: True, 145: True, 240: True, 260: False} / 등 돌림 80: True 150: False 30: True |  |
| check_stage1 | PASS | ok |  |
| check_stamina | PASS | draw ok |  |
| check_stomp | PASS | 50px cursor low, far        held : shown torso  pose chop   -> ALIVE |  |
| check_tells | PASS | ok |  |
| check_toolcmp | PASS | ok |  |
| check_top2 | PASS | ok |  |
| check_tough2 | PASS | staggered (shoved): [(3, 8), (4, 2)] |  |
| check_ui | PASS | ok |  |
| check_ui_screens | PASS | check_ui_screens: PASS |  |
| check_variants | PASS | ok 18 rows |  |
| check_walk | PASS | ok |  |
| check_weapon_swap | PASS | PASS weapon swap |  |
| check_zombie_spawn | PASS | OK |  |

되돌린 그림 65개(점검이 바꾼 docs/planning 그림): docs/planning/attack_tells.png, docs/planning/attack_variants_game.png, docs/planning/bench_z2_day.png, docs/planning/bench_z2_night.png, docs/planning/bench_z3_day.png, docs/planning/bench_z3_night.png, docs/planning/bench_z4_day.png, docs/planning/bench_z4_night.png, docs/planning/death_card.png, docs/planning/dev_sliders.png, docs/planning/hero_walk_south.gif, docs/planning/hero_walk_south_strip.png, docs/planning/real_0_after.png, docs/planning/real_0_hit.png, docs/planning/real_1_after.png, docs/planning/real_1_hit.png, docs/planning/realism.png, docs/planning/s1_near_item.png, docs/planning/s2_exit.png, docs/planning/s2b_sign.png, docs/planning/s3_summary.png, docs/planning/shadow.png, docs/planning/shot_feel_ab/A_z2_day_L_f1.png, docs/planning/shot_feel_ab/A_z2_day_R_f1.png, docs/planning/shot_feel_ab/A_z2_night_L_f1.png, docs/planning/shot_feel_ab/A_z2_night_R_f1.png, docs/planning/shot_feel_ab/A_z3_day_L_f1.png, docs/planning/shot_feel_ab/A_z3_day_R_f1.png, docs/planning/shot_feel_ab/A_z3_night_L_f1.png, docs/planning/shot_feel_ab/A_z3_night_R_f1.png, docs/planning/shot_feel_ab/A_z4_day_L_f1.png, docs/planning/shot_feel_ab/A_z4_day_R_f1.png, docs/planning/shot_feel_ab/A_z4_night_L_f1.png, docs/planning/shot_feel_ab/A_z4_night_R_f1.png, docs/planning/shot_feel_ab/B_z2_day_L_f1.png, docs/planning/shot_feel_ab/B_z2_day_R_f1.png, docs/planning/shot_feel_ab/B_z2_night_L_f1.png, docs/planning/shot_feel_ab/B_z2_night_R_f1.png, docs/planning/shot_feel_ab/B_z3_day_L_f1.png, docs/planning/shot_feel_ab/B_z3_day_R_f1.png, docs/planning/shot_feel_ab/B_z3_night_L_f1.png, docs/planning/shot_feel_ab/B_z3_night_R_f1.png, docs/planning/shot_feel_ab/B_z4_day_L_f1.png, docs/planning/shot_feel_ab/B_z4_day_R_f1.png, docs/planning/shot_feel_ab/B_z4_night_L_f1.png, docs/planning/shot_feel_ab/B_z4_night_R_f1.png, docs/planning/shot_feel_ab/default_z2_day_L_f1.png, docs/planning/shot_feel_ab/default_z2_day_R_f1.png, docs/planning/shot_feel_ab/default_z2_night_L_f1.png, docs/planning/shot_feel_ab/default_z2_night_R_f1.png, docs/planning/shot_feel_ab/default_z3_day_L_f1.png, docs/planning/shot_feel_ab/default_z3_day_R_f1.png, docs/planning/shot_feel_ab/default_z3_night_L_f1.png, docs/planning/shot_feel_ab/default_z3_night_R_f1.png, docs/planning/shot_feel_ab/default_z4_day_L_f1.png, docs/planning/shot_feel_ab/default_z4_day_R_f1.png, docs/planning/shot_feel_ab/default_z4_night_L_f1.png, docs/planning/shot_feel_ab/default_z4_night_R_f1.png, docs/planning/sneak_8dirs_game.png, docs/planning/spawn.png, docs/planning/stage1.png, docs/planning/tool_vs_pixellab.gif, docs/planning/tool_vs_pixellab_strip.png, docs/planning/ui_bag.png, docs/planning/ui_hud.png
