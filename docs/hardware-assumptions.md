# Hardware assumptions and open questions

Source of concept: supplied ESP32-C3 Wireless Bike Radar & Smart Tail Light v3 guide and the project review. No hardware procurement, primary datasheet review or measurement has been performed in this starter.

| Candidate / topic | Unverified assumption | Evidence needed |
|---|---|---|
| DFRobot C4001 SEN0609 | guide claims 24 GHz, nominal 25 m and UART | confirm exact SKU/datasheet, target types, update rate, range/speed units, direction, output format, detection on moving platform |
| Long-range radar | 100–150 m desirable, 60/77 GHz evaluation candidates not selected | characterize antenna field, sensitivity, multi-target outputs, permitted band/use, power, size, cost |
| ESP32-C3/S3 | candidate processor with enough compute and interfaces | select board, pin mux, UART voltage, memory and SDK version |
| ESP-NOW | candidate private link | verify SDK capabilities, encryption/key storage, session freshness, latency and coexistence |
| ANT+ / Wahoo ROAM v3 | eventual cycle-computer integration may be possible | verify device profile access, Nordic/other radio hardware compatibility, certification/licensing and interoperability |
| Rear LEDs | guide suggests WS2812B; not selected | LED driver current, logic levels, thermal/optical performance, permissible lighting modes |
| LiPo / charger | guide suggests 1 Ah pack and TP4056; 2–3 Ah is a provisional envelope only | battery protection, power-path/charging design, regulator, cutoff, enclosure safety, measured energy budget |
| Packaging | seatpost mounting, rear-facing radar | validated retention, water/impact/temperature, RF-transparent radome, visibility, seatpost compatibility |
| Road use | no compliance or performance established | applicable UK radio and lighting rules, controlled validation, risk review before public-road use |

No pinout, schematic, price or order list is specified. Do not wire a battery directly based on this project. The simulator's range, noise, target capacity and sampling cadence are hypothetical. Real radar's data availability, measurement sign, timestamp, accuracy, clutter rejection and multiple-target capability remain unknown. All firmware and PCB work is deferred.
