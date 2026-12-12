# Redraw geometry report

Each redraw `X.png` has `X.json` beside it: the table frame, every zone, circle, line and label in table units (pixels of the printed picture, origin top-left, y down), the printed distances (`dimensions`, with the centimetres read from the labels) and a scale check. `units_per_cm` is the length of each printed arrow in picture units divided by its printed centimetres. When every arrow gives about the same value the picture is to scale and positions can be converted to cm directly. When they differ, use the printed centimetres, not pixel positions.

| Batch | Map | Picture size | Printed distances | Units per cm (median) | To scale |
|---|---|---|---|---|---|
| R1 | m04-treasure-fleet | 485 x 263 | 0 |  | no printed distances |
| R1 | m05-cadian-line | 777 x 393 | 2 | 4.117 | yes |
| R1 | m09-siege | 140 x 140 | 2 | 0.85 | no (0.775 to 0.925) |
| R1 | nem-tearing-flanks | 180 x 120 | 3 | 1.0 | yes |
| R1 | tv-patrol-war-a | 180 x 120 | 0 |  | no printed distances |
| R1 | tv-patrol-war-b | 180 x 120 | 2 | 1.0 | yes |
| R1 | wr-commerce-raiders | 653 x 360 | 6 | 3.631 | no (3.0 to 4.933) |
| R1 | wr-eisner-incident | 445 x 278 | 0 |  | no printed distances |
| R1 | wr-shattered-gate | 180 x 120 | 0 |  | no printed distances |
| R1 | wr-solblade-kill-the-hive | 180 x 107 | 2 | 1.0 | yes |
| R1 | wr-the-trap | 180 x 120 | 2 | 0.95 | yes |
| R2 | fm01-assault-on-prayen | 970 x 565 | 1 | 8.133 | yes |
| R2 | fm01-pursuit-at-resvar-six | 967 x 425 | 1 | 2.433 | yes |
| R2 | fo28-port-maw-blockade | 385 x 624 | 6 | 3.426 | no (2.324 to 25.667) |
| R2 | m04-evacuation | 490 x 260 | 4 | 2.241 | no (1.933 to 2.55) |
| R2 | m06-ahriman | 740 x 377 | 1 | 3.067 | yes |
| R2 | m08-antioc-2 | 745 x 388 | 0 |  | no printed distances |
| R2 | m08-execution-hour | 747 x 467 | 2 | 2.88 | yes |
| R2 | m10-macragge | 742 x 427 | 4 | 4.303 | no (2.467 to 4.6) |
| R2 | m12-numitor | 631 x 403 | 2 | 3.5 | yes |
| R2 | m13-cold-passage | 635 x 399 | 1 | 2.36 | yes |
| R2 | m14-cerberus-2-warp-space | 736 x 383 | 6 | 3.333 | yes |
| R2 | m14-cerberus-3-hold-the-line | 740 x 350 | 1 | 1.767 | yes |
| R2 | m14-cerberus-4-apotheosis | 854 x 443 | 4 | 4.452 | yes |
| R2 | m14-gauntlet | 740 x 390 | 1 | 3.733 | yes |
| R2 | m14-parols-bait | 745 x 425 | 1 | 3.95 | yes |
| R2 | m16-bairsten-prime | 868 x 405 | 5 | 3.8 | no (3.233 to 4.6) |
| R2 | m16-belis-corona-battle | 887 x 422 | 3 | 7.167 | no (6.667 to 59.133) |
| R2 | m16-crown-belt | 873 x 412 | 3 | 3.867 | no (3.867 to 5.167) |
| R2 | privateer-s1-wolf-packs | 1042 x 790 | 2 | 4.367 | yes |
| R3 | dd-another-day | 663 x 467 | 1 | 3.267 | yes |
| R3 | dd-barrage | 682 x 448 | 4 | 15.697 | no (3.067 to 55.4) |
| R3 | dd-crossfire | 593 x 419 | 4 | 2.947 | no (2.144 to 11.85) |
| R3 | dd-hunter-cadre | 473 x 472 | 2 | 3.4 | yes |
| R3 | dd-hunter-prey | 593 x 592 | 6 | 4.562 | no (4.125 to 5.075) |
| R3 | dd-into-darkness | 491 x 187 | 4 | 2.779 | no (2.283 to 3.4) |
| R3 | dd-light-and-darkness | 593 x 402 | 5 | 3.417 | no (3.056 to 10.25) |
| R3 | dd-silent-strike | 590 x 239 | 4 | 5.362 | no (1.967 to 11.7) |
| R3 | dd-stolen-goods | 475 x 474 | 3 | 3.967 | no (2.9 to 11.9) |
| R3 | pk-space-hulk-convoy | 333 x 278 | 5 | 2.067 | no (2.044 to 2.85) |
| R3 | tv-bbgm-defensive-ring | 410 x 210 | 4 | 1.533 | yes |
| R3 | tv-bbgm-retrieval | 415 x 195 | 1 | 1.667 | yes |
| R3 | tv-pirate-hulks-revised | 415 x 165 | 1 | 1.383 | yes |
| R3 | tv-points-of-interest | 405 x 205 | 8 | 2.222 | no (1.317 to 2.333) |
| R3 | tv-star-fort-assault-deployment-a | 407 x 210 | 3 | 1.733 | yes |
| R3 | tv-star-fort-assault-deployment-b | 430 x 212 | 3 | 1.767 | yes |
| R3 | ws-torpedo-run | 502 x 285 | 2 | 1.567 | yes |
| R4 | adv-black-hole | 574 x 380 | 2 | 2.284 | yes |
| R4 | adv-brace-for-impact | 570 x 380 | 2 | 2.8 | yes |
| R4 | adv-capture-station | 570 x 380 | 2 | 2.725 | yes |
| R4 | adv-road-to-hell | 574 x 380 | 4 | 2.417 | no (2.2 to 2.633) |
| R4 | adv-unexpected-encounter | 570 x 380 | 0 |  | no printed distances |
| R4 | adv-wrecks-o-plenty | 570 x 380 | 2 | 2.725 | yes |
| R4 | nem-ambush | 444 x 426 | 2 | 3.942 | yes |
| R4 | nem-capture-hulk | 508 x 375 | 2 | 33.867 | yes |
| R4 | nem-death-governor | 403 x 400 | 1 | 1.4 | yes |
| R4 | nem-great-armada | 487 x 320 | 2 | 2.9 | yes |
| R4 | nem-gunnery-practice | 330 x 315 | 0 |  | no printed distances |
| R4 | nem-guns-naravona | 630 x 377 | 1 | 3.438 | yes |
| R4 | nem-kravertus | 700 x 378 | 2 | 3.9 | yes |
| R4 | nem-line-gehenna | 608 x 388 | 3 | 5.067 | no (4.7 to 6.431) |
| R4 | nem-longest-travel | 490 x 320 | 2 | 1.222 | yes |
| R4 | nem-recon-force | 483 x 320 | 1 | 4.817 | yes |
| R4 | nem-shadow-comet | 285 x 295 | 1 | 3.244 | yes |
| R4 | nem-titan-clash | 631 x 420 | 3 | 3.4 | yes |
| R4 | tp-a1-manna | 733 x 380 | 1 | 2.867 | yes |
| R4 | tp-a2-road-to-hell | 730 x 380 | 1 | 2.9 | yes |
| R4 | tp-a3-space-power | 741 x 380 | 1 | 2.578 | yes |
| R4 | tp-a4-edge-of-warp | 627 x 380 | 2 | 2.35 | yes |
| R4 | tp-a5-scavenger-hunt | 623 x 380 | 2 | 2.4 | yes |
| R4 | tp-a6-black-hole | 627 x 380 | 2 | 2.4 | yes |
| R4 | tp-b1-sink-bismark | 619 x 380 | 2 | 2.417 | yes |
| R4 | tp-b2-supply-run | 619 x 380 | 2 | 2.4 | yes |
| R4 | tp-b3-unexpected-encounter | 627 x 380 | 0 |  | no printed distances |
| R4 | tp-b4-derelict-base | 619 x 380 | 2 | 2.4 | yes |
| R4 | tp-b5-research-platform | 619 x 380 | 2 | 3.6 | yes |
| R4 | tp-b6-retrieve-salvage | 619 x 380 | 2 | 3.6 | yes |
| R4 | tp-c1-protect-salvage | 619 x 380 | 2 | 3.6 | yes |
| R4 | tp-c2-brace-for-impact | 619 x 380 | 2 | 3.6 | yes |
| R4 | tp-c3-wrecks | 619 x 380 | 2 | 3.6 | yes |
| R4 | tp-c4-neutron-star | 619 x 380 | 2 | 3.6 | yes |
| R4 | tp-c5-shepard-moon | 619 x 380 | 2 | 3.6 | yes |
| R4 | tp-c6-hide-seek | 619 x 380 | 2 | 3.6 | yes |
| R5 | wr-battle-of-srinagar | 640 x 388 | 3 | 3.15 | yes |
| R5 | wr-convoy-battle | 600 x 450 | 4 | 2.619 | yes |
| R5 | wr-engagement-at-norduun | 640 x 409 | 8 | 3.522 | no (2.565 to 3.634) |
| R5 | wr-fall-of-arcianr | 600 x 391 | 2 | 2.249 | no (0.68 to 3.818) |
| R5 | wr-fall-of-hyra | 640 x 370 | 5 | 2.936 | no (2.403 to 3.804) |
| R5 | wr-fleet-engagement-variant | 640 x 422 | 4 | 4.019 | no (3.723 to 4.337) |
| R5 | wr-minor-engagement-a | 480 x 480 | 0 |  | no printed distances |
| R5 | wr-minor-engagement-b | 480 x 481 | 0 |  | no printed distances |
| R5 | wr-mobeel-narrows | 640 x 473 | 2 | 3.478 | yes |
| R5 | wr-scavengers-assemble | 620 x 347 | 3 | 2.901 | no (2.875 to 20.667) |
| R5 | wr-solblade-ahbtospars-folly | 640 x 381 | 3 | 1.493 | no (1.469 to 4.599) |
| R5 | wr-solblade-asteroids | 640 x 378 | 0 |  | no printed distances |
| R5 | wr-solblade-do-not-falter | 640 x 381 | 1 | 2.643 | yes |
| R5 | wr-solblade-let-them-burn | 640 x 359 | 1 | 1.128 | yes |
| R5 | wr-solblade-master-node | 640 x 361 | 2 | 1.369 | no (1.199 to 1.538) |
| R5 | wr-space-wolf-hunter-hunted | 600 x 307 | 2 | 5.305 | yes |
| R5 | wr-space-wolf-wolf-hunt | 620 x 355 | 3 | 1.909 | yes |
| R5 | wr-unknown-weapons | 520 x 519 | 2 | 1.611 | yes |
| R5 | wr-who-goes-there | 560 x 305 | 4 | 2.83 | no (2.157 to 3.807) |

Totals: 102 maps; 64 to scale, 27 not to scale, 11 with no printed distance.
