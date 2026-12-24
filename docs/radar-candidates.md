# Phase 2 radar candidate study

## Live bench checkpoint

**24 December bench update.** The LD2451 kit is connected to the Mac through
its USB serial adapter. A 60-second away/return capture yielded 61 single-target
reports, 30 packets with zero payload length and 33 unframed bytes. Reported
range fell from 5 m to 2 m while the direction byte remained 01 (receding
according to protocol v1.03). A subsequent helper-confirmed outward and return walk with both directions
enabled yielded 29 outward reports (00, 2 to 6 m), then 34 return reports
(01, decreasing to 2 m). Three later reports at 2 m carried 00 without a
confirmed movement label. The bench monitor uses this unit’s observed mapping;
the firmware version and applicability to other units remain unverified.

Use the [live bench monitor and walking test](../README.md#live-ld2451-bench-monitor-and-walking-test)
to collect host receipt times and prompt markers. The older raw capture can be
replayed without timing. Physical movement, firmware settings and target identity
remain independent checks.

## Home experiment checkpoint · 17 December 2026

**Awaiting delivery.** The owner confirmed ordering the devices from eBay. The selections discussed were the Hi-Link LD2451 radar test kit (radar, USB-to-serial adapter and push-on leads) and the ESP32-S3 N16R8 board with the “Type-C Soldered Pin” option. Exact order variants and kit contents still need confirmation on arrival. The ANT+ board is deferred. [Radar listing](https://www.ebay.co.uk/itm/305682194068) · [ESP32 listing](https://www.ebay.co.uk/itm/205292415746)

**Resume on arrival.** Check the fitted headers, adapter labels and leads before applying power. Start with the stationary radar powered through the kit’s USB adapter and view its reports over Bluetooth in HLKRadarTool. Record what the app shows as one target approaches, recedes and leaves view. This first observation uses the radar’s factory firmware. The ESP32 can stay boxed until the UART capture experiment. [Hi-Link user manual](https://make.net.za/wp-content/datasheets/HLK%20LD2451%20User%20Manual%20v1.0.pdf#page=7)

### Next bench step — record one minute on the Mac

Unplug the USB adapter before attaching the jumpers. Match the printed labels on the fitted pins. Confirm that the adapter supplies 5 V and its RX input accepts the radar’s 3.3 V serial signal. If the two power wires are already fitted for the phone test, add just the third wire. TX sends the radar readings and RX receives them.

```text
LD2451 radar (large board)        USB adapter (small board)
VIN  ◄────────── power ────────── 5V
GND  ──────────────────────────── GND
 TX  ────────── readings ───────► RX     USB plug → Mac
 RX  (leave empty)
```

Run `ls /dev/cu.*` on the Mac before and after plugging in the adapter. From the project folder, substitute the newly appeared port name in this command.

```sh
python3 -m simulator.record_ld2451 /dev/cu.YOUR-ADAPTER
```

Leave the radar stationary and connected for the full 60 seconds. The recorder prints the file path and byte count. Zero bytes means the Mac received no data. A zero-target observation requires a complete, decoded radar report.

**Software checkpoint.** Run `python3 -m simulator.ld2451 --example` from the repository root. The published packet decodes to 40 m approaching, 30 m receding and 95 m approaching. The offline reader also accepts aligned binary recordings. Native and Docker suites passed with 43 C++ assertions and 33 Python tests. [Verification record](verification.md)

**Next software task.** Try the raw USB recorder on the laptop using the command in the [bench reader guide](../README.md#ld2451-bench-reader). Adding monotonic host receipt times remains pending. For the first bench run, observe one quiet minute, then disconnect the adapter. Check whether the powered radar actually sends zero-target reports and whether the recorder distinguishes them from silence or disconnection. Replay an aligned recording with `python3 -m simulator.ld2451 --file /path/to/reports.bin`. Keep capture logs out of Git. Integration with the simulator dashboard remains pending.

No hardware measurements have been taken. Bicycle-mounted range and tracking performance remain open.

Research scope is a rear-facing, moving bicycle and a prospective 100–150 m vehicle-detection range. These are manufacturer reference configurations. VeloRadar has measured none of them.

| Board and firmware | Manufacturer evidence | Implication for VeloRadar |
|---|---|---|
| DFRobot C4001 SEN0609, distance/speed mode | The UART report carries at most one target, always numbered 1, with distance from 0–25 m and speed from 0–10 m/s. Its field list has no acquisition timestamp or direction flag. [SEN0609 protocol §3.2](https://dfimg.dfrobot.com/5ea64bf6cf1d8c7738ad2881/wiki/3b88a4ecd7d7f18918a0fa8ba1f970c6.pdf#page=22) | Exclude from the long-range, multi-target shortlist. The fixed number cannot establish which vehicle produced consecutive reports. |
| Texas Instruments IWR1642BOOST, TIDEP-0090 traffic monitoring | TI describes a 70 m intersection configuration with multi-vehicle tracking, and compares track positions and velocities with video from a fixed installation. The example uses 50 ms frames. [TI traffic monitoring guide §§1, 7](https://www.ti.com/lit/ug/tidud31b/tidud31b.pdf) | Useful comparison for the tracking experiment. The documented geometry and range differ from the bicycle objective. The frame interval alone cannot establish capture age. |
| Texas Instruments AWR1843BOOST, TIDEP-01021 corner radar | TI describes tracking up to 24 objects and a 150 m range for vehicle-sized targets in this configuration. [TI design guide §1.2](https://www.ti.com/lit/ug/tiduev0/tiduev0.pdf) | The reviewed MRR and beamsteering firmware needs changes to supply track identity and measurement time. See the source review below. |
| smartmicro DRVEGRD 171 MSE, Ethernet object interface v3.0.0 | Manufacturer driver exposes an object ID and a separate measurement timestamp. The extra-long-range mode lists 180 m passenger-car sensitivity. [Driver](https://github.com/smartmicro/smartmicro_ros2_radars/blob/master/umrr_ros2_driver/src/smartmicro_radar_node.cpp) · [171 MSE datasheet, p. 12](https://www.smartmicro.com/wp-content/uploads/2026/03/DRVEGRD_171_MSE_Mobile_Speed_Enforcement_Data_Sheet.pdf#page=12) | Lead for a recorded-data evaluation. Signed closing speed per tracked object and suitability for a bicycle remain open. |

## Wahoo TRACKR RADAR hardware reference

For the WF153 filing (FCC ID PADWF153), radar antenna exhibit 8186162 names the FEM11-F09. The exhibit's SHA-256 matches the mirrored document. TeraSilIC identifies the radar IC on that exact module as the **TS24GTR11S-P**, a 24 GHz single-transmitter, single-receiver front end. This identification is specific to the filed design and comes from matching documents. A production-board chip marking and the downstream tracking processor remain unverified. [FCC exhibit record](https://fccid.io/PADWF153/Test-Report/Antenna-specification-radar-8186162) · [Antenna specification, p. 1](https://manuals.plus/m/e1cf7b5ef079192fe83dfed3e440615c5762962b0c74d141f1df5e7965e20c5a) · [TeraSilIC module specification](https://www.terasilic.com/products)

### FEM11-F09 integration assessment

**Physical fit.** TeraSilIC specifies a 14.50 × 45.60 × 2.05 mm module and a 60° antenna pattern in both axes at −12 dB. That angle describes antenna response. Target detection distance across the beam and angular accuracy for individual vehicles still require evidence. Wahoo lists 150 m sensitivity for its complete TRACKR. A standalone F09 range or power measurement in a VeloRadar configuration remains open. [FEM11-F09 specification](https://www.terasilic.com/front-end-modules) · [Wahoo product specifications](https://support.wahoofitness.com/hc/en-us/articles/26243298964754-TRACKR-RADAR-Information-and-FAQ)

**Signal path.** At chip level, the TS24GTR11S-P generates FMCW chirps, accepts SPI configuration and provides analog in-phase and quadrature intermediate-frequency outputs. Its register definitions are in a separate programming manual. The module-level carrier interface and which signals are exposed still need confirmation. If the delivered interface is analog, the acquisition board must sample both channels in time with the chirps. Processing then has to estimate range and signed radial speed, suppress moving-platform clutter, associate detections across frames and report measurement time and health. A portable VeloRadar adapter can consume the resulting tracks. [TeraSilIC chip datasheet v1.0.0, §§4, 6, 8, mirrored copy](https://offer-product.oss-cn-beijing.aliyuncs.com/product/offer/attachment/null/file/subPdf_348215_189325_20220919-174136598.pdf)

**Integration options.** TeraSilIC documents a bicycle E-Mirror using the same radar chip and an AT32F403ACCU7 signal processor. That establishes a separate processor in the E-Mirror. Its firmware, module variant and output contract would need independent verification for use here. TeraSilIC also advertises OEM radar subsystems, tracking algorithms and CAN integration. The material reviewed did not establish a public F09-specific evaluation-kit SKU, SDK, packet definition or downloadable capture. [E-Mirror specifications](https://archive.terasilic.com/system-bike-radar-e-mirror) · [OEM integration options](https://www.terasilic.com/en-product-radar)

**Evidence to request from TeraSilIC before selecting a board**

1. Identify an orderable F09 evaluation carrier or rear-radar subsystem and its firmware revision. Does it expose raw samples, detections or tracked objects? Ask for the interface specification, host example, programming manual and software licensing terms for the available level.
2. For tracked output, obtain a short offline recording of two approaching vehicles, one leaving, a receding target and an empty interval. Obtain the meanings of track IDs and their reuse, range and speed units/sign, capture clock, sequence, validity and stale/fault indicators. A receiver disconnect or sensor restart should be distinguishable from a healthy empty frame.
3. For raw output, obtain paired I/Q samples, sampling and chirp timing, scaling, dropped-sample markers and independent target motion. This supports a signal-processing feasibility experiment before any new acquisition hardware.
4. Obtain target-specific detection and miss data at 100–150 m, the mounting geometry, update rate and latency, and operating power for the whole acquisition and processing board in that mode. Request evaluation availability and price separately. [TeraSilIC OEM contact](https://www.terasilic.com/contact)

## DRVEGRD 171 MSE protocol evaluation

The specific candidate is the 171 **MSE** with onboard vehicle tracking. The manufacturer lists Ethernet interface v3.0.0 for sensor firmware V1.5.0 and V1.6.0. Its object-list callback reads the vendor measurement timestamp separately from the port timestamp and reads each object's ID, XYZ position, absolute speed, heading, idle cycles and status. The corresponding target-list callback exposes range and radial speed. These are separate lists. The existence of both streams does not establish a per-object Doppler association. [Firmware matrix](https://github.com/smartmicro/smartmicro_ros2_radars/blob/master/Readme.md) · [Manufacturer callbacks](https://github.com/smartmicro/smartmicro_ros2_radars/blob/master/umrr_ros2_driver/src/smartmicro_radar_node.cpp#L2108-L2220)

For bicycle use, the first question is whether consecutive positions for the same ID and measurement times yield a usable closing speed. Compare the negative change in slant range per second against independent known motion, including a receding target. Quantify noise and the delay introduced by differencing. The vendor describes a built-in estimate of the host vehicle's speed from stationary returns and optional external vehicle speed and yaw input. Rear-facing bicycle performance with sparse stationary returns remains unmeasured. [Moving-platform tracking, pp. 17–19](https://www.smartmicro.com/wp-content/uploads/2026/03/DRVEGRD_171_MSE_Mobile_Speed_Enforcement_Data_Sheet.pdf#page=17)

In extra-long-range mode, the listed passenger-car sensitivity is 180 m. The specification lists a typical cycle of up to 55 ms and processing latency of two to four cycles. At a 55 ms cycle this gives 110–220 ms before transport and host processing. The listed housing is 97 × 143 × 25.7 mm, with mass below 455 g and consumption below 7 W. Actual endurance and tracking range on a bicycle require measurements. [171 MSE specifications, p. 12](https://www.smartmicro.com/wp-content/uploads/2026/03/DRVEGRD_171_MSE_Mobile_Speed_Enforcement_Data_Sheet.pdf#page=12)

The next evidence is a timestamped capture of both lists from one identified firmware build, with host receive times, sensor fault/status messages and known motion. Include two simultaneous targets, one disappearing, a healthy empty interval, and a restart. Check ID retention and reuse, the measurement clock's units, epoch and reset, data age against the 500 ms limit, signed closing speed, and explicit handling of excess targets. The manufacturer driver supports capture-file input. No matching capture was verified in this evaluation. [Driver inputs and outputs](https://github.com/smartmicro/smartmicro_ros2_radars/blob/master/Readme.md)

## AWR1843BOOST source evaluation

**Decision.** Defer a VeloRadar hardware purchase on the strength of the stock serial output. Position and signed velocity are usable for a planar experiment. Both reviewed demos discard the identity needed for per-vehicle hysteresis and timestamp the output after processing. Changing the firmware is the most direct route to testing this board against the existing contract.

**Scope.** This review pins TI mmWave Automotive Toolbox **3.6.0**, labs `lab0007_medium_range_radar` and `lab0011_mrr_beamsteering`. The two directories each include a binary named `xwr18xx_mrr_demo.bin`. Record the full lab path, firmware hash and build configuration with any future capture. Both inspected source configurations enable the MRR120 profile and alternate MRR with USRR. The 150 m vehicle figure above is from TI’s reference design. The source setting is also distinct from measured detection range. [TI package manifest](https://dev.ti.com/tirex/content/mmwave_automotive_toolbox_3_6_0/.metadata/.tirex/package.tirex.json) · [MRR configuration](https://dev.ti.com/tirex/content/mmwave_automotive_toolbox_3_6_0/labs/lab0007_medium_range_radar/src/common/mrr_config_consts.h) · [Beamsteering configuration](https://dev.ti.com/tirex/content/mmwave_automotive_toolbox_3_6_0/labs/lab0011_mrr_beamsteering/src/common/mrr_config_consts.h)

| VeloRadar input | Evidence from the packet writer and host decoder | Consequence |
|---|---|---|
| Track ID | The writer skips invalid, immature and aged tracks, then packs survivors into consecutive records. Each record contains six 16-bit fields for X/Y position, velocity and size. It omits the internal slot and its allocation history. | When the first of two tracks disappears, the second can become row one. A row number cannot identify a vehicle. Export an ID tied to each track allocation and handle sensor restart as a new session. |
| Range and signed closing speed | The decoder reads signed X, Y, Vx and Vy with scale from the payload. It computes planar range and projects velocity onto the outward radial axis. | Negate that projection for positive closing. A zero-range record cannot be projected. The track lacks height, so full slant range is unresolved. |
| Measurement time | The DSP copies the frame-start interrupt counter, but reads the cycle counter while constructing the completed output packet. The controller subsequently writes the packet to UART. | Frame number helps identify sequence. Device cycles describe output preparation. Export a measurement-time marker or demonstrate a bounded mapping to acquisition time, then map the device clock to host monotonic time. |
| Empty frames and faults | The MRR writer emits a track list only when reportable tracks exist. The USRR processing path supplies different output. A busy logging buffer can skip an entire output. | A complete MRR packet with zero reportable tracks, a USRR packet and silence require distinct handling. Health and data age still need independent evidence. |
| Capacity and first warning | The source configures 32 tracker slots and suppresses reports below a maturity threshold of 10 tracker ticks. | Test explicit overflow at the engine’s 16-target boundary. Measure time to first reported track separately from serial delivery latency. |

The report layout, filtering, packet timing and serial writes come from the same TI release. The file-playback decoder was byte-identical across the two labs. [Track structure](https://dev.ti.com/tirex/content/mmwave_automotive_toolbox_3_6_0/labs/lab0007_medium_range_radar/src/dss/dss_data_path.h) · [MRR track packing](https://dev.ti.com/tirex/content/mmwave_automotive_toolbox_3_6_0/labs/lab0007_medium_range_radar/src/dss/dss_data_path.c) · [Beamsteering track packing](https://dev.ti.com/tirex/content/mmwave_automotive_toolbox_3_6_0/labs/lab0011_mrr_beamsteering/src/dss/dss_data_path.c) · [DSP packet writer](https://dev.ti.com/tirex/content/mmwave_automotive_toolbox_3_6_0/labs/lab0011_mrr_beamsteering/src/dss/dss_main.c) · [UART writer](https://dev.ti.com/tirex/content/mmwave_automotive_toolbox_3_6_0/labs/lab0007_medium_range_radar/src/mss/mss_main.c) · [TI playback decoder](https://dev.ti.com/tirex/content/mmwave_automotive_toolbox_3_6_0/labs/lab0007_medium_range_radar/gui/MRRvisualization/read_file_and_plot_object_location.m)

### Replay evidence

I checked two synthetic track payloads against the source layout. Each had one Q7 record at planar position (3, 4) m and zero X velocity. Y velocity of −5 and +5 m/s yielded 5 m range and closing speeds of +4 and −4 m/s respectively. With explicitly synthetic ID 7, healthy status and times of 100 and 200 ms, the existing compiled tracker returned IMMINENT (1.25 s range/closing) and NO_DETECTION. This verifies the sign conversion on those vectors. It leaves sensor output, timestamp accuracy and ID continuity untested.

The two lab directories in TI’s release archive include firmware and playback code. I found no matching raw UART recording there or in the public manufacturer material reviewed. A real replay still needs consecutive raw data-port bytes with the exact binary/configuration, known approach and recession, two simultaneous targets, one disappearing and an empty interval. Such a recording can verify packet decoding and expose reordering. Identity and acquisition timing still need producer-side evidence. [TI release archive](https://software-dl.ti.com/ccs/esd/tirex/zips/mmwave_automotive_toolbox_3_6_0/all/mmwave_automotive_toolbox_3_6_0__all.zip)

Before a selection, a separately scoped bench evaluation would need independent distance and speed references, two simultaneous targets, track loss and reacquisition, stationary clutter, capture-to-delivery latency and measured operating power. Bicycle-mounted detection range, ID continuity and energy consumption remain open for all candidates.
