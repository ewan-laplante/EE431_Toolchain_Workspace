v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {SKY130 transistor-level testbench | extension-full | 131072 vectors} 100 -400 0 0 .82 .82 {}
T {Each input source has a separate ground lead; 1.8 V supply; 100 ns/vector.} 100 -325 0 0 .55 .55 {}
C {Sklansky_16bit_extension_custom_SKY130.sym} 3300 1250 0 0 {name=xDUT}
C {TB_VSOURCE.sym} 260 175 0 0 {name=VA8 value="PULSE(0 1.8 100n 100p 100p 100n 200n)"}
N 260 120 260 45 {lab=A8}
C {devices/lab_pin.sym} 260 45 0 0 {name=lab00730 lab=A8}
N 260 230 260 290 {lab=0}
C {devices/lab_pin.sym} 260 290 0 0 {name=lab00731 lab=0}
C {TB_VSOURCE.sym} 740 175 0 0 {name=VB8 value="PULSE(0 1.8 25600n 100p 100p 25600n 51200n)"}
N 740 120 740 45 {lab=B8}
C {devices/lab_pin.sym} 740 45 0 0 {name=lab00732 lab=B8}
N 740 230 740 290 {lab=0}
C {devices/lab_pin.sym} 740 290 0 0 {name=lab00733 lab=0}
C {TB_VSOURCE.sym} 1220 175 0 0 {name=VA9 value="PULSE(0 1.8 200n 100p 100p 200n 400n)"}
N 1220 120 1220 45 {lab=A9}
C {devices/lab_pin.sym} 1220 45 0 0 {name=lab00734 lab=A9}
N 1220 230 1220 290 {lab=0}
C {devices/lab_pin.sym} 1220 290 0 0 {name=lab00735 lab=0}
C {TB_VSOURCE.sym} 1700 175 0 0 {name=VB9 value="PULSE(0 1.8 51200n 100p 100p 51200n 102400n)"}
N 1700 120 1700 45 {lab=B9}
C {devices/lab_pin.sym} 1700 45 0 0 {name=lab00736 lab=B9}
N 1700 230 1700 290 {lab=0}
C {devices/lab_pin.sym} 1700 290 0 0 {name=lab00737 lab=0}
C {TB_VSOURCE.sym} 2180 175 0 0 {name=VA10 value="PULSE(0 1.8 400n 100p 100p 400n 800n)"}
N 2180 120 2180 45 {lab=A10}
C {devices/lab_pin.sym} 2180 45 0 0 {name=lab00738 lab=A10}
N 2180 230 2180 290 {lab=0}
C {devices/lab_pin.sym} 2180 290 0 0 {name=lab00739 lab=0}
C {TB_VSOURCE.sym} 2660 175 0 0 {name=VB10 value="PULSE(0 1.8 102400n 100p 100p 102400n 204800n)"}
N 2660 120 2660 45 {lab=B10}
C {devices/lab_pin.sym} 2660 45 0 0 {name=lab00740 lab=B10}
N 2660 230 2660 290 {lab=0}
C {devices/lab_pin.sym} 2660 290 0 0 {name=lab00741 lab=0}
C {TB_VSOURCE.sym} 260 435 0 0 {name=VA11 value="PULSE(0 1.8 800n 100p 100p 800n 1600n)"}
N 260 380 260 305 {lab=A11}
C {devices/lab_pin.sym} 260 305 0 0 {name=lab00742 lab=A11}
N 260 490 260 550 {lab=0}
C {devices/lab_pin.sym} 260 550 0 0 {name=lab00743 lab=0}
C {TB_VSOURCE.sym} 740 435 0 0 {name=VB11 value="PULSE(0 1.8 204800n 100p 100p 204800n 409600n)"}
N 740 380 740 305 {lab=B11}
C {devices/lab_pin.sym} 740 305 0 0 {name=lab00744 lab=B11}
N 740 490 740 550 {lab=0}
C {devices/lab_pin.sym} 740 550 0 0 {name=lab00745 lab=0}
C {TB_VSOURCE.sym} 1220 435 0 0 {name=VA12 value="PULSE(0 1.8 1600n 100p 100p 1600n 3200n)"}
N 1220 380 1220 305 {lab=A12}
C {devices/lab_pin.sym} 1220 305 0 0 {name=lab00746 lab=A12}
N 1220 490 1220 550 {lab=0}
C {devices/lab_pin.sym} 1220 550 0 0 {name=lab00747 lab=0}
C {TB_VSOURCE.sym} 1700 435 0 0 {name=VB12 value="PULSE(0 1.8 409600n 100p 100p 409600n 819200n)"}
N 1700 380 1700 305 {lab=B12}
C {devices/lab_pin.sym} 1700 305 0 0 {name=lab00748 lab=B12}
N 1700 490 1700 550 {lab=0}
C {devices/lab_pin.sym} 1700 550 0 0 {name=lab00749 lab=0}
C {TB_VSOURCE.sym} 2180 435 0 0 {name=VA13 value="PULSE(0 1.8 3200n 100p 100p 3200n 6400n)"}
N 2180 380 2180 305 {lab=A13}
C {devices/lab_pin.sym} 2180 305 0 0 {name=lab00750 lab=A13}
N 2180 490 2180 550 {lab=0}
C {devices/lab_pin.sym} 2180 550 0 0 {name=lab00751 lab=0}
C {TB_VSOURCE.sym} 2660 435 0 0 {name=VB13 value="PULSE(0 1.8 819200n 100p 100p 819200n 1638400n)"}
N 2660 380 2660 305 {lab=B13}
C {devices/lab_pin.sym} 2660 305 0 0 {name=lab00752 lab=B13}
N 2660 490 2660 550 {lab=0}
C {devices/lab_pin.sym} 2660 550 0 0 {name=lab00753 lab=0}
C {TB_VSOURCE.sym} 260 695 0 0 {name=VA14 value="PULSE(0 1.8 6400n 100p 100p 6400n 12800n)"}
N 260 640 260 565 {lab=A14}
C {devices/lab_pin.sym} 260 565 0 0 {name=lab00754 lab=A14}
N 260 750 260 810 {lab=0}
C {devices/lab_pin.sym} 260 810 0 0 {name=lab00755 lab=0}
C {TB_VSOURCE.sym} 740 695 0 0 {name=VB14 value="PULSE(0 1.8 1638400n 100p 100p 1638400n 3276800n)"}
N 740 640 740 565 {lab=B14}
C {devices/lab_pin.sym} 740 565 0 0 {name=lab00756 lab=B14}
N 740 750 740 810 {lab=0}
C {devices/lab_pin.sym} 740 810 0 0 {name=lab00757 lab=0}
C {TB_VSOURCE.sym} 1220 695 0 0 {name=VA15 value="PULSE(0 1.8 12800n 100p 100p 12800n 25600n)"}
N 1220 640 1220 565 {lab=A15}
C {devices/lab_pin.sym} 1220 565 0 0 {name=lab00758 lab=A15}
N 1220 750 1220 810 {lab=0}
C {devices/lab_pin.sym} 1220 810 0 0 {name=lab00759 lab=0}
C {TB_VSOURCE.sym} 1700 695 0 0 {name=VB15 value="PULSE(0 1.8 3276800n 100p 100p 3276800n 6553600n)"}
N 1700 640 1700 565 {lab=B15}
C {devices/lab_pin.sym} 1700 565 0 0 {name=lab00760 lab=B15}
N 1700 750 1700 810 {lab=0}
C {devices/lab_pin.sym} 1700 810 0 0 {name=lab00761 lab=0}
C {TB_VSOURCE.sym} 2180 695 0 0 {name=VG7_0 value="PULSE(0 1.8 6553600n 100p 100p 6553600n 13107200n)"}
N 2180 640 2180 565 {lab=G7_0}
C {devices/lab_pin.sym} 2180 565 0 0 {name=lab00762 lab=G7_0}
N 2180 750 2180 810 {lab=0}
C {devices/lab_pin.sym} 2180 810 0 0 {name=lab00763 lab=0}
N 2990 850 2860 850 {lab=A8}
C {devices/lab_pin.sym} 2860 850 0 0 {name=lab00764 lab=A8}
N 2990 900 2860 900 {lab=B8}
C {devices/lab_pin.sym} 2860 900 0 0 {name=lab00765 lab=B8}
N 2990 950 2860 950 {lab=A9}
C {devices/lab_pin.sym} 2860 950 0 0 {name=lab00766 lab=A9}
N 2990 1000 2860 1000 {lab=B9}
C {devices/lab_pin.sym} 2860 1000 0 0 {name=lab00767 lab=B9}
N 2990 1050 2860 1050 {lab=A10}
C {devices/lab_pin.sym} 2860 1050 0 0 {name=lab00768 lab=A10}
N 2990 1100 2860 1100 {lab=B10}
C {devices/lab_pin.sym} 2860 1100 0 0 {name=lab00769 lab=B10}
N 2990 1150 2860 1150 {lab=A11}
C {devices/lab_pin.sym} 2860 1150 0 0 {name=lab00770 lab=A11}
N 2990 1200 2860 1200 {lab=B11}
C {devices/lab_pin.sym} 2860 1200 0 0 {name=lab00771 lab=B11}
N 2990 1250 2860 1250 {lab=A12}
C {devices/lab_pin.sym} 2860 1250 0 0 {name=lab00772 lab=A12}
N 2990 1300 2860 1300 {lab=B12}
C {devices/lab_pin.sym} 2860 1300 0 0 {name=lab00773 lab=B12}
N 2990 1350 2860 1350 {lab=A13}
C {devices/lab_pin.sym} 2860 1350 0 0 {name=lab00774 lab=A13}
N 2990 1400 2860 1400 {lab=B13}
C {devices/lab_pin.sym} 2860 1400 0 0 {name=lab00775 lab=B13}
N 2990 1450 2860 1450 {lab=A14}
C {devices/lab_pin.sym} 2860 1450 0 0 {name=lab00776 lab=A14}
N 2990 1500 2860 1500 {lab=B14}
C {devices/lab_pin.sym} 2860 1500 0 0 {name=lab00777 lab=B14}
N 2990 1550 2860 1550 {lab=A15}
C {devices/lab_pin.sym} 2860 1550 0 0 {name=lab00778 lab=A15}
N 2990 1600 2860 1600 {lab=B15}
C {devices/lab_pin.sym} 2860 1600 0 0 {name=lab00779 lab=B15}
N 2990 1650 2860 1650 {lab=G7_0}
C {devices/lab_pin.sym} 2860 1650 0 0 {name=lab00780 lab=G7_0}
N 3610 1050 3740 1050 {lab=S8}
C {devices/lab_pin.sym} 3740 1050 0 0 {name=lab00781 lab=S8}
N 3610 1100 3740 1100 {lab=S9}
C {devices/lab_pin.sym} 3740 1100 0 0 {name=lab00782 lab=S9}
N 3610 1150 3740 1150 {lab=S10}
C {devices/lab_pin.sym} 3740 1150 0 0 {name=lab00783 lab=S10}
N 3610 1200 3740 1200 {lab=S11}
C {devices/lab_pin.sym} 3740 1200 0 0 {name=lab00784 lab=S11}
N 3610 1250 3740 1250 {lab=S12}
C {devices/lab_pin.sym} 3740 1250 0 0 {name=lab00785 lab=S12}
N 3610 1300 3740 1300 {lab=S13}
C {devices/lab_pin.sym} 3740 1300 0 0 {name=lab00786 lab=S13}
N 3610 1350 3740 1350 {lab=S14}
C {devices/lab_pin.sym} 3740 1350 0 0 {name=lab00787 lab=S14}
N 3610 1400 3740 1400 {lab=S15}
C {devices/lab_pin.sym} 3740 1400 0 0 {name=lab00788 lab=S15}
N 3610 1450 3740 1450 {lab=Cout}
C {devices/lab_pin.sym} 3740 1450 0 0 {name=lab00789 lab=Cout}
N 3300 640 3300 530 {lab=VDD}
C {devices/lab_pin.sym} 3300 530 0 0 {name=lab00790 lab=VDD}
N 3300 1860 3300 1970 {lab=0}
C {devices/lab_pin.sym} 3300 1970 0 0 {name=lab00791 lab=0}
T {1.8 V VDD SUPPLY} 100 2730 0 0 .53 .53 {}
C {TB_VSOURCE.sym} 260 2900 0 0 {name=VSUP value=1.8}
N 260 2845 260 2770 {lab=VDD}
C {devices/lab_pin.sym} 260 2770 0 0 {name=lab00792 lab=VDD}
N 260 2955 260 3015 {lab=0}
C {devices/lab_pin.sym} 260 3015 0 0 {name=lab00793 lab=0}
T {SKY130 TT MODEL, TRANSIENT ANALYSIS AND WAVEFORM EXPORT} 120 3430 0 0 .55 .55 {}
C {TB_SPICE_COMMANDS.sym} 550 3580 0 0 {name=NGSPICE
value="* SKY130 1.8 V TT; configure_models.py updates path
.lib /usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice tt
.temp 27
.options reltol=1e-4
.control
set wr_singlescale
set wr_vecnames
option numdgt=15
tran 2n 13107200n 0 2n
wrdata sklansky16_extension_full_transient.dat v(a8) v(b8) v(a9) v(b9) v(a10) v(b10) v(a11) v(b11) v(a12) v(b12) v(a13) v(b13) v(a14) v(b14) v(a15) v(b15) v(g7_0) v(s8) v(s9) v(s10) v(s11) v(s12) v(s13) v(s14) v(s15) v(cout)
.endc"
}
