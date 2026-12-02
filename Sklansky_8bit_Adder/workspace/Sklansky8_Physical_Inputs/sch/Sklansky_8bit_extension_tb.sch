v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {8-bit upper extension: independent 1024-vector exhaustive SPICE} 100 -400 0 0 0.80 0.80 {}
T {Supply: 1.8 V | vector period: 100 ns | sample each vector after 50 ns} 100 -325 0 0 0.51 0.51 {}
T {Sources are intentionally spaced to prevent accidental input-to-ground shorts.} 100 -265 0 0 0.47 0.47 {}
C {Sklansky_8bit_extension_custom_SKY130.sym} 2650 870 0 0 {name=xDUT}
T {DUT: custom SKY130 transistor hierarchy} 2240 -110 0 0 0.58 0.58 {}
T {INDEPENDENT INPUT STIMULUS} 110 -110 0 0 0.58 0.58 {}
C {TB_VSOURCE.sym} 260 170 0 0 {name=VA4 value="PULSE(0 1.8 100n 100p 100p 100n 200n)"}
N 260 115 260 40 {lab=A4}
C {devices/lab_pin.sym} 260 40 0 0 {name=lab0194 lab=A4}
N 260 225 260 285 {lab=0}
C {devices/lab_pin.sym} 260 285 0 0 {name=lab0195 lab=0}
C {TB_VSOURCE.sym} 260 430 0 0 {name=VB4 value="PULSE(0 1.8 1.6u 100p 100p 1.6u 3.2u)"}
N 260 375 260 300 {lab=B4}
C {devices/lab_pin.sym} 260 300 0 0 {name=lab0196 lab=B4}
N 260 485 260 545 {lab=0}
C {devices/lab_pin.sym} 260 545 0 0 {name=lab0197 lab=0}
C {TB_VSOURCE.sym} 260 690 0 0 {name=VA5 value="PULSE(0 1.8 200n 100p 100p 200n 400n)"}
N 260 635 260 560 {lab=A5}
C {devices/lab_pin.sym} 260 560 0 0 {name=lab0198 lab=A5}
N 260 745 260 805 {lab=0}
C {devices/lab_pin.sym} 260 805 0 0 {name=lab0199 lab=0}
C {TB_VSOURCE.sym} 260 950 0 0 {name=VB5 value="PULSE(0 1.8 3.2u 100p 100p 3.2u 6.4u)"}
N 260 895 260 820 {lab=B5}
C {devices/lab_pin.sym} 260 820 0 0 {name=lab0200 lab=B5}
N 260 1005 260 1065 {lab=0}
C {devices/lab_pin.sym} 260 1065 0 0 {name=lab0201 lab=0}
C {TB_VSOURCE.sym} 260 1210 0 0 {name=VA6 value="PULSE(0 1.8 400n 100p 100p 400n 800n)"}
N 260 1155 260 1080 {lab=A6}
C {devices/lab_pin.sym} 260 1080 0 0 {name=lab0202 lab=A6}
N 260 1265 260 1325 {lab=0}
C {devices/lab_pin.sym} 260 1325 0 0 {name=lab0203 lab=0}
C {TB_VSOURCE.sym} 820 170 0 0 {name=VB6 value="PULSE(0 1.8 6.4u 100p 100p 6.4u 12.8u)"}
N 820 115 820 40 {lab=B6}
C {devices/lab_pin.sym} 820 40 0 0 {name=lab0204 lab=B6}
N 820 225 820 285 {lab=0}
C {devices/lab_pin.sym} 820 285 0 0 {name=lab0205 lab=0}
C {TB_VSOURCE.sym} 820 430 0 0 {name=VA7 value="PULSE(0 1.8 800n 100p 100p 800n 1.6u)"}
N 820 375 820 300 {lab=A7}
C {devices/lab_pin.sym} 820 300 0 0 {name=lab0206 lab=A7}
N 820 485 820 545 {lab=0}
C {devices/lab_pin.sym} 820 545 0 0 {name=lab0207 lab=0}
C {TB_VSOURCE.sym} 820 690 0 0 {name=VB7 value="PULSE(0 1.8 12.8u 100p 100p 12.8u 25.6u)"}
N 820 635 820 560 {lab=B7}
C {devices/lab_pin.sym} 820 560 0 0 {name=lab0208 lab=B7}
N 820 745 820 805 {lab=0}
C {devices/lab_pin.sym} 820 805 0 0 {name=lab0209 lab=0}
C {TB_VSOURCE.sym} 820 950 0 0 {name=VG3_0 value="PULSE(0 1.8 25.6u 100p 100p 25.6u 51.2u)"}
N 820 895 820 820 {lab=G3_0}
C {devices/lab_pin.sym} 820 820 0 0 {name=lab0210 lab=G3_0}
N 820 1005 820 1065 {lab=0}
C {devices/lab_pin.sym} 820 1065 0 0 {name=lab0211 lab=0}
C {TB_VSOURCE.sym} 820 1210 0 0 {name=VP3_0 value="PULSE(0 1.8 51.2u 100p 100p 51.2u 102.4u)"}
N 820 1155 820 1080 {lab=P3_0}
C {devices/lab_pin.sym} 820 1080 0 0 {name=lab0212 lab=P3_0}
N 820 1265 820 1325 {lab=0}
C {devices/lab_pin.sym} 820 1325 0 0 {name=lab0213 lab=0}
N 2340 649 2180 649 {lab=A4}
C {devices/lab_pin.sym} 2180 649 0 0 {name=lab0214 lab=A4}
N 2340 698 2180 698 {lab=B4}
C {devices/lab_pin.sym} 2180 698 0 0 {name=lab0215 lab=B4}
N 2340 747 2180 747 {lab=A5}
C {devices/lab_pin.sym} 2180 747 0 0 {name=lab0216 lab=A5}
N 2340 796 2180 796 {lab=B5}
C {devices/lab_pin.sym} 2180 796 0 0 {name=lab0217 lab=B5}
N 2340 845 2180 845 {lab=A6}
C {devices/lab_pin.sym} 2180 845 0 0 {name=lab0218 lab=A6}
N 2340 894 2180 894 {lab=B6}
C {devices/lab_pin.sym} 2180 894 0 0 {name=lab0219 lab=B6}
N 2340 943 2180 943 {lab=A7}
C {devices/lab_pin.sym} 2180 943 0 0 {name=lab0220 lab=A7}
N 2340 992 2180 992 {lab=B7}
C {devices/lab_pin.sym} 2180 992 0 0 {name=lab0221 lab=B7}
N 2340 1041 2180 1041 {lab=G3_0}
C {devices/lab_pin.sym} 2180 1041 0 0 {name=lab0222 lab=G3_0}
N 2340 1090 2180 1090 {lab=P3_0}
C {devices/lab_pin.sym} 2180 1090 0 0 {name=lab0223 lab=P3_0}
N 2960 732 3120 732 {lab=S4}
C {devices/lab_pin.sym} 3120 732 0 0 {name=lab0224 lab=S4}
N 2960 787 3120 787 {lab=S5}
C {devices/lab_pin.sym} 3120 787 0 0 {name=lab0225 lab=S5}
N 2960 842 3120 842 {lab=S6}
C {devices/lab_pin.sym} 3120 842 0 0 {name=lab0226 lab=S6}
N 2960 897 3120 897 {lab=S7}
C {devices/lab_pin.sym} 3120 897 0 0 {name=lab0227 lab=S7}
N 2960 952 3120 952 {lab=G7_0}
C {devices/lab_pin.sym} 3120 952 0 0 {name=lab0228 lab=G7_0}
N 2960 1007 3120 1007 {lab=P7_0}
C {devices/lab_pin.sym} 3120 1007 0 0 {name=lab0229 lab=P7_0}
N 2650 530 2650 395 {lab=VDD}
C {devices/lab_pin.sym} 2650 395 0 0 {name=lab0230 lab=VDD}
N 2650 1210 2650 1345 {lab=0}
C {devices/lab_pin.sym} 2650 1345 0 0 {name=lab0231 lab=0}
T {1.8 V SUPPLY} 1380 1430 0 0 0.53 0.53 {}
C {TB_VSOURCE.sym} 1550 1600 0 0 {name=VSUP value=1.8}
N 1550 1545 1550 1470 {lab=VDD}
N 1550 1655 1550 1715 {lab=0}
C {devices/lab_pin.sym} 1550 1470 0 0 {name=lab0232 lab=VDD}
C {devices/lab_pin.sym} 1550 1715 0 0 {name=lab0233 lab=0}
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
tran 2n 102400n 0 2n
wrdata sklansky8_ext1024_transient.dat v(a4) v(b4) v(a5) v(b5) v(a6) v(b6) v(a7) v(b7) v(g3_0) v(p3_0) v(s4) v(s5) v(s6) v(s7) v(g7_0) v(p7_0)
.endc"
}
