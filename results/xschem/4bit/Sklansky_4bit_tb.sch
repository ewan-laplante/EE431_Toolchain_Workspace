v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {4-BIT SKLANSKY ADDER | EXHAUSTIVE TRANSISTOR-LEVEL TESTBENCH} 120 -400 0 0 0.85 0.85 {}
T {8 independent sources test all 256 A/B combinations (Cin = 0).} 120 -315 0 0 0.56 0.56 {}
T {Period per vector: 50 ns. Read outputs after 25 ns of settle time.} 120 -260 0 0 0.52 0.52 {}
T {RUN: bash scripts/run_exhaustive.sh  |  RESULT: PASS / FAIL for S[3:0], G3_0, P3_0} 120 -200 0 0 0.50 0.50 {}
T {INPUT SOURCES | binary-count stimulus} 120 -85 0 0 0.59 0.59 {}
T {DUT | your original 22 custom gates / SKY130 transistors} 1350 -85 0 0 0.59 0.59 {}
C {Sklansky_4bit_custom_SKY130.sym} 1490 800 0 0 {name=xDUT}
C {TB_VSOURCE.sym} 270 170 0 0 {name=VA0 value="PULSE(0 1.8 50n 100p 100p 50n 100n)"}
N 270 115 270 40 {lab=A0}
C {devices/lab_pin.sym} 270 40 0 0 {name=srcp0 lab=A0}
N 270 225 270 275 {lab=0}
C {devices/lab_pin.sym} 270 275 0 0 {name=srcg0 lab=0}
N 1065 630 1190 630 {lab=A0}
C {devices/lab_pin.sym} 1065 630 0 0 {name=inp0 lab=A0}
C {TB_VSOURCE.sym} 690 170 0 0 {name=VB0 value="PULSE(0 1.8 800n 100p 100p 800n 1.6u)"}
N 690 115 690 40 {lab=B0}
C {devices/lab_pin.sym} 690 40 0 0 {name=srcp1 lab=B0}
N 690 225 690 275 {lab=0}
C {devices/lab_pin.sym} 690 275 0 0 {name=srcg1 lab=0}
N 1065 680 1190 680 {lab=B0}
C {devices/lab_pin.sym} 1065 680 0 0 {name=inp1 lab=B0}
C {TB_VSOURCE.sym} 270 405 0 0 {name=VA1 value="PULSE(0 1.8 100n 100p 100p 100n 200n)"}
N 270 350 270 310 {lab=A1}
C {devices/lab_pin.sym} 270 310 0 0 {name=srcp2 lab=A1}
N 270 460 270 510 {lab=0}
C {devices/lab_pin.sym} 270 510 0 0 {name=srcg2 lab=0}
N 1065 730 1190 730 {lab=A1}
C {devices/lab_pin.sym} 1065 730 0 0 {name=inp2 lab=A1}
C {TB_VSOURCE.sym} 690 405 0 0 {name=VB1 value="PULSE(0 1.8 1.6u 100p 100p 1.6u 3.2u)"}
N 690 350 690 310 {lab=B1}
C {devices/lab_pin.sym} 690 310 0 0 {name=srcp3 lab=B1}
N 690 460 690 510 {lab=0}
C {devices/lab_pin.sym} 690 510 0 0 {name=srcg3 lab=0}
N 1065 780 1190 780 {lab=B1}
C {devices/lab_pin.sym} 1065 780 0 0 {name=inp3 lab=B1}
C {TB_VSOURCE.sym} 270 640 0 0 {name=VA2 value="PULSE(0 1.8 200n 100p 100p 200n 400n)"}
N 270 585 270 545 {lab=A2}
C {devices/lab_pin.sym} 270 545 0 0 {name=srcp4 lab=A2}
N 270 695 270 745 {lab=0}
C {devices/lab_pin.sym} 270 745 0 0 {name=srcg4 lab=0}
N 1065 830 1190 830 {lab=A2}
C {devices/lab_pin.sym} 1065 830 0 0 {name=inp4 lab=A2}
C {TB_VSOURCE.sym} 690 640 0 0 {name=VB2 value="PULSE(0 1.8 3.2u 100p 100p 3.2u 6.4u)"}
N 690 585 690 545 {lab=B2}
C {devices/lab_pin.sym} 690 545 0 0 {name=srcp5 lab=B2}
N 690 695 690 745 {lab=0}
C {devices/lab_pin.sym} 690 745 0 0 {name=srcg5 lab=0}
N 1065 880 1190 880 {lab=B2}
C {devices/lab_pin.sym} 1065 880 0 0 {name=inp5 lab=B2}
C {TB_VSOURCE.sym} 270 875 0 0 {name=VA3 value="PULSE(0 1.8 400n 100p 100p 400n 800n)"}
N 270 820 270 780 {lab=A3}
C {devices/lab_pin.sym} 270 780 0 0 {name=srcp6 lab=A3}
N 270 930 270 980 {lab=0}
C {devices/lab_pin.sym} 270 980 0 0 {name=srcg6 lab=0}
N 1065 930 1190 930 {lab=A3}
C {devices/lab_pin.sym} 1065 930 0 0 {name=inp6 lab=A3}
C {TB_VSOURCE.sym} 690 875 0 0 {name=VB3 value="PULSE(0 1.8 6.4u 100p 100p 6.4u 12.8u)"}
N 690 820 690 780 {lab=B3}
C {devices/lab_pin.sym} 690 780 0 0 {name=srcp7 lab=B3}
N 690 930 690 980 {lab=0}
C {devices/lab_pin.sym} 690 980 0 0 {name=srcg7 lab=0}
N 1065 980 1190 980 {lab=B3}
C {devices/lab_pin.sym} 1065 980 0 0 {name=inp7 lab=B3}
N 1790 655 2000 655 {lab=S0}
C {devices/lab_pin.sym} 2000 655 0 0 {name=outp0 lab=S0}
N 1790 710 2000 710 {lab=S1}
C {devices/lab_pin.sym} 2000 710 0 0 {name=outp1 lab=S1}
N 1790 765 2000 765 {lab=S2}
C {devices/lab_pin.sym} 2000 765 0 0 {name=outp2 lab=S2}
N 1790 820 2000 820 {lab=S3}
C {devices/lab_pin.sym} 2000 820 0 0 {name=outp3 lab=S3}
N 1790 875 2000 875 {lab=G3_0}
C {devices/lab_pin.sym} 2000 875 0 0 {name=outp4 lab=G3_0}
N 1790 930 2000 930 {lab=P3_0}
C {devices/lab_pin.sym} 2000 930 0 0 {name=outp5 lab=P3_0}
N 1490 300 1490 440 {lab=VDD}
C {devices/lab_pin.sym} 1490 300 0 0 {name=pVDD lab=VDD}
N 1490 1160 1490 1270 {lab=0}
C {devices/lab_pin.sym} 1490 1270 0 0 {name=pGND lab=0}
T {1.8 V SUPPLY | reference ground 0} 950 1115 0 0 0.52 0.52 {}
C {TB_VSOURCE.sym} 1100 1330 0 0 {name=VSUP value=1.8}
N 1100 1275 1100 1195 {lab=VDD}
C {devices/lab_pin.sym} 1100 1195 0 0 {name=sVDD lab=VDD}
N 1100 1385 1100 1450 {lab=0}
C {devices/lab_pin.sym} 1100 1450 0 0 {name=sGND lab=0}
T {MODEL + TRAN + WAVEFORM EXPORT  |  Edit MODEL path when needed} 120 1030 0 0 0.53 0.53 {}
C {TB_SPICE_COMMANDS.sym} 380 1140 0 0 {name=NGSPICE
value="* Sky130 TT models; edit below if your PDK path differs.
.lib /usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice tt
.temp 27
.options reltol=1e-4
.control
set wr_singlescale
set wr_vecnames
option numdgt=15
tran 1n 12.8u 0 1n
wrdata sklansky4_transient.dat v(a0) v(b0) v(a1) v(b1) v(a2) v(b2) v(a3) v(b3) v(s0) v(s1) v(s2) v(s3) v(g3_0) v(p3_0)
.endc"
}
T {SPICE outputs write sklansky4_transient.dat into the ngspice working directory.} 120 1250 0 0 0.47 0.47 {}
T {The run script locates your SKY130 models and checks all 256 settled vectors.} 120 1290 0 0 0.47 0.47 {}
