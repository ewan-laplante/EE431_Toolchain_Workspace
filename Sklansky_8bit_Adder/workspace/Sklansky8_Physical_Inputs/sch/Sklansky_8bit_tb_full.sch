v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {Complete 8-bit adder: 65536-vector EXHAUSTIVE SPICE} 100 -400 0 0 0.80 0.80 {}
T {Supply: 1.8 V | vector period: 100 ns | sample each vector after 50 ns} 100 -325 0 0 0.51 0.51 {}
T {Sources are intentionally spaced to prevent accidental input-to-ground shorts.} 100 -265 0 0 0.47 0.47 {}
C {Sklansky_8bit_custom_SKY130.sym} 2650 870 0 0 {name=xDUT}
T {DUT: custom SKY130 transistor hierarchy} 2240 -110 0 0 0.58 0.58 {}
T {INDEPENDENT INPUT STIMULUS} 110 -110 0 0 0.58 0.58 {}
C {TB_VSOURCE.sym} 260 170 0 0 {name=VA0 value="PULSE(0 1.8 100n 100p 100p 100n 200n)"}
N 260 115 260 40 {lab=A0}
C {devices/lab_pin.sym} 260 40 0 0 {name=lab0296 lab=A0}
N 260 225 260 285 {lab=0}
C {devices/lab_pin.sym} 260 285 0 0 {name=lab0297 lab=0}
C {TB_VSOURCE.sym} 260 430 0 0 {name=VB0 value="PULSE(0 1.8 25.6u 100p 100p 25.6u 51.2u)"}
N 260 375 260 300 {lab=B0}
C {devices/lab_pin.sym} 260 300 0 0 {name=lab0298 lab=B0}
N 260 485 260 545 {lab=0}
C {devices/lab_pin.sym} 260 545 0 0 {name=lab0299 lab=0}
C {TB_VSOURCE.sym} 260 690 0 0 {name=VA1 value="PULSE(0 1.8 200n 100p 100p 200n 400n)"}
N 260 635 260 560 {lab=A1}
C {devices/lab_pin.sym} 260 560 0 0 {name=lab0300 lab=A1}
N 260 745 260 805 {lab=0}
C {devices/lab_pin.sym} 260 805 0 0 {name=lab0301 lab=0}
C {TB_VSOURCE.sym} 260 950 0 0 {name=VB1 value="PULSE(0 1.8 51.2u 100p 100p 51.2u 102.4u)"}
N 260 895 260 820 {lab=B1}
C {devices/lab_pin.sym} 260 820 0 0 {name=lab0302 lab=B1}
N 260 1005 260 1065 {lab=0}
C {devices/lab_pin.sym} 260 1065 0 0 {name=lab0303 lab=0}
C {TB_VSOURCE.sym} 260 1210 0 0 {name=VA2 value="PULSE(0 1.8 400n 100p 100p 400n 800n)"}
N 260 1155 260 1080 {lab=A2}
C {devices/lab_pin.sym} 260 1080 0 0 {name=lab0304 lab=A2}
N 260 1265 260 1325 {lab=0}
C {devices/lab_pin.sym} 260 1325 0 0 {name=lab0305 lab=0}
C {TB_VSOURCE.sym} 260 1470 0 0 {name=VB2 value="PULSE(0 1.8 102.4u 100p 100p 102.4u 204.8u)"}
N 260 1415 260 1340 {lab=B2}
C {devices/lab_pin.sym} 260 1340 0 0 {name=lab0306 lab=B2}
N 260 1525 260 1585 {lab=0}
C {devices/lab_pin.sym} 260 1585 0 0 {name=lab0307 lab=0}
C {TB_VSOURCE.sym} 260 1730 0 0 {name=VA3 value="PULSE(0 1.8 800n 100p 100p 800n 1.6u)"}
N 260 1675 260 1600 {lab=A3}
C {devices/lab_pin.sym} 260 1600 0 0 {name=lab0308 lab=A3}
N 260 1785 260 1845 {lab=0}
C {devices/lab_pin.sym} 260 1845 0 0 {name=lab0309 lab=0}
C {TB_VSOURCE.sym} 260 1990 0 0 {name=VB3 value="PULSE(0 1.8 204.8u 100p 100p 204.8u 409.6u)"}
N 260 1935 260 1860 {lab=B3}
C {devices/lab_pin.sym} 260 1860 0 0 {name=lab0310 lab=B3}
N 260 2045 260 2105 {lab=0}
C {devices/lab_pin.sym} 260 2105 0 0 {name=lab0311 lab=0}
C {TB_VSOURCE.sym} 820 170 0 0 {name=VA4 value="PULSE(0 1.8 1.6u 100p 100p 1.6u 3.2u)"}
N 820 115 820 40 {lab=A4}
C {devices/lab_pin.sym} 820 40 0 0 {name=lab0312 lab=A4}
N 820 225 820 285 {lab=0}
C {devices/lab_pin.sym} 820 285 0 0 {name=lab0313 lab=0}
C {TB_VSOURCE.sym} 820 430 0 0 {name=VB4 value="PULSE(0 1.8 409.6u 100p 100p 409.6u 819.2u)"}
N 820 375 820 300 {lab=B4}
C {devices/lab_pin.sym} 820 300 0 0 {name=lab0314 lab=B4}
N 820 485 820 545 {lab=0}
C {devices/lab_pin.sym} 820 545 0 0 {name=lab0315 lab=0}
C {TB_VSOURCE.sym} 820 690 0 0 {name=VA5 value="PULSE(0 1.8 3.2u 100p 100p 3.2u 6.4u)"}
N 820 635 820 560 {lab=A5}
C {devices/lab_pin.sym} 820 560 0 0 {name=lab0316 lab=A5}
N 820 745 820 805 {lab=0}
C {devices/lab_pin.sym} 820 805 0 0 {name=lab0317 lab=0}
C {TB_VSOURCE.sym} 820 950 0 0 {name=VB5 value="PULSE(0 1.8 819.2u 100p 100p 819.2u 1638.4u)"}
N 820 895 820 820 {lab=B5}
C {devices/lab_pin.sym} 820 820 0 0 {name=lab0318 lab=B5}
N 820 1005 820 1065 {lab=0}
C {devices/lab_pin.sym} 820 1065 0 0 {name=lab0319 lab=0}
C {TB_VSOURCE.sym} 820 1210 0 0 {name=VA6 value="PULSE(0 1.8 6.4u 100p 100p 6.4u 12.8u)"}
N 820 1155 820 1080 {lab=A6}
C {devices/lab_pin.sym} 820 1080 0 0 {name=lab0320 lab=A6}
N 820 1265 820 1325 {lab=0}
C {devices/lab_pin.sym} 820 1325 0 0 {name=lab0321 lab=0}
C {TB_VSOURCE.sym} 820 1470 0 0 {name=VB6 value="PULSE(0 1.8 1638.4u 100p 100p 1638.4u 3276.8u)"}
N 820 1415 820 1340 {lab=B6}
C {devices/lab_pin.sym} 820 1340 0 0 {name=lab0322 lab=B6}
N 820 1525 820 1585 {lab=0}
C {devices/lab_pin.sym} 820 1585 0 0 {name=lab0323 lab=0}
C {TB_VSOURCE.sym} 820 1730 0 0 {name=VA7 value="PULSE(0 1.8 12.8u 100p 100p 12.8u 25.6u)"}
N 820 1675 820 1600 {lab=A7}
C {devices/lab_pin.sym} 820 1600 0 0 {name=lab0324 lab=A7}
N 820 1785 820 1845 {lab=0}
C {devices/lab_pin.sym} 820 1845 0 0 {name=lab0325 lab=0}
C {TB_VSOURCE.sym} 820 1990 0 0 {name=VB7 value="PULSE(0 1.8 3276.8u 100p 100p 3276.8u 6553.6u)"}
N 820 1935 820 1860 {lab=B7}
C {devices/lab_pin.sym} 820 1860 0 0 {name=lab0326 lab=B7}
N 820 2045 820 2105 {lab=0}
C {devices/lab_pin.sym} 820 2105 0 0 {name=lab0327 lab=0}
N 2340 502 2180 502 {lab=A0}
C {devices/lab_pin.sym} 2180 502 0 0 {name=lab0328 lab=A0}
N 2340 551 2180 551 {lab=B0}
C {devices/lab_pin.sym} 2180 551 0 0 {name=lab0329 lab=B0}
N 2340 600 2180 600 {lab=A1}
C {devices/lab_pin.sym} 2180 600 0 0 {name=lab0330 lab=A1}
N 2340 649 2180 649 {lab=B1}
C {devices/lab_pin.sym} 2180 649 0 0 {name=lab0331 lab=B1}
N 2340 698 2180 698 {lab=A2}
C {devices/lab_pin.sym} 2180 698 0 0 {name=lab0332 lab=A2}
N 2340 747 2180 747 {lab=B2}
C {devices/lab_pin.sym} 2180 747 0 0 {name=lab0333 lab=B2}
N 2340 796 2180 796 {lab=A3}
C {devices/lab_pin.sym} 2180 796 0 0 {name=lab0334 lab=A3}
N 2340 845 2180 845 {lab=B3}
C {devices/lab_pin.sym} 2180 845 0 0 {name=lab0335 lab=B3}
N 2340 894 2180 894 {lab=A4}
C {devices/lab_pin.sym} 2180 894 0 0 {name=lab0336 lab=A4}
N 2340 943 2180 943 {lab=B4}
C {devices/lab_pin.sym} 2180 943 0 0 {name=lab0337 lab=B4}
N 2340 992 2180 992 {lab=A5}
C {devices/lab_pin.sym} 2180 992 0 0 {name=lab0338 lab=A5}
N 2340 1041 2180 1041 {lab=B5}
C {devices/lab_pin.sym} 2180 1041 0 0 {name=lab0339 lab=B5}
N 2340 1090 2180 1090 {lab=A6}
C {devices/lab_pin.sym} 2180 1090 0 0 {name=lab0340 lab=A6}
N 2340 1139 2180 1139 {lab=B6}
C {devices/lab_pin.sym} 2180 1139 0 0 {name=lab0341 lab=B6}
N 2340 1188 2180 1188 {lab=A7}
C {devices/lab_pin.sym} 2180 1188 0 0 {name=lab0342 lab=A7}
N 2340 1237 2180 1237 {lab=B7}
C {devices/lab_pin.sym} 2180 1237 0 0 {name=lab0343 lab=B7}
N 2960 622 3120 622 {lab=S0}
C {devices/lab_pin.sym} 3120 622 0 0 {name=lab0344 lab=S0}
N 2960 677 3120 677 {lab=S1}
C {devices/lab_pin.sym} 3120 677 0 0 {name=lab0345 lab=S1}
N 2960 732 3120 732 {lab=S2}
C {devices/lab_pin.sym} 3120 732 0 0 {name=lab0346 lab=S2}
N 2960 787 3120 787 {lab=S3}
C {devices/lab_pin.sym} 3120 787 0 0 {name=lab0347 lab=S3}
N 2960 842 3120 842 {lab=S4}
C {devices/lab_pin.sym} 3120 842 0 0 {name=lab0348 lab=S4}
N 2960 897 3120 897 {lab=S5}
C {devices/lab_pin.sym} 3120 897 0 0 {name=lab0349 lab=S5}
N 2960 952 3120 952 {lab=S6}
C {devices/lab_pin.sym} 3120 952 0 0 {name=lab0350 lab=S6}
N 2960 1007 3120 1007 {lab=S7}
C {devices/lab_pin.sym} 3120 1007 0 0 {name=lab0351 lab=S7}
N 2960 1062 3120 1062 {lab=G7_0}
C {devices/lab_pin.sym} 3120 1062 0 0 {name=lab0352 lab=G7_0}
N 2960 1117 3120 1117 {lab=P7_0}
C {devices/lab_pin.sym} 3120 1117 0 0 {name=lab0353 lab=P7_0}
N 2650 380 2650 245 {lab=VDD}
C {devices/lab_pin.sym} 2650 245 0 0 {name=lab0354 lab=VDD}
N 2650 1360 2650 1495 {lab=0}
C {devices/lab_pin.sym} 2650 1495 0 0 {name=lab0355 lab=0}
T {1.8 V SUPPLY} 1380 1430 0 0 0.53 0.53 {}
C {TB_VSOURCE.sym} 1550 1600 0 0 {name=VSUP value=1.8}
N 1550 1545 1550 1470 {lab=VDD}
N 1550 1655 1550 1715 {lab=0}
C {devices/lab_pin.sym} 1550 1470 0 0 {name=lab0356 lab=VDD}
C {devices/lab_pin.sym} 1550 1715 0 0 {name=lab0357 lab=0}
T {MODEL + TRAN + WAVEFORM EXPORT} 100 2350 0 0 0.55 0.55 {}
C {TB_SPICE_COMMANDS.sym} 370 2460 0 0 {name=NGSPICE
value="* SKY130 TT test; model path updated by configure_models.py
.lib /usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice tt
.temp 27
.options reltol=1e-4
.control
set wr_singlescale
set wr_vecnames
option numdgt=15
tran 2n 6553600n 0 2n
wrdata sklansky8_full65536_transient.dat v(a0) v(b0) v(a1) v(b1) v(a2) v(b2) v(a3) v(b3) v(a4) v(b4) v(a5) v(b5) v(a6) v(b6) v(a7) v(b7) v(s0) v(s1) v(s2) v(s3) v(s4) v(s5) v(s6) v(s7) v(g7_0) v(p7_0)
.endc"
}
