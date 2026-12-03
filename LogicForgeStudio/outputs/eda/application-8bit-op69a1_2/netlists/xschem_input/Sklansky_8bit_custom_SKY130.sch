v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {COMPLETE 8-BIT SKLANSKY ADDER | two reusable hierarchical blocks} 180 -350 0 0 0.86 0.86 {}
T {Lower 4 bits: verified 4-bit Sklansky adder, Cin=0. Upper 4 bits: supplied CircuitVerse extension.} 180 -280 0 0 0.58 0.58 {}
T {G3_0 and P3_0 feed the extension. All eight sums and G7_0/P7_0 are available.} 180 -220 0 0 0.52 0.52 {}
C {Sklansky_4bit_custom_SKY130.sym} 950 870 0 0 {name=xLOW}
C {Sklansky_8bit_extension_custom_SKY130.sym} 2350 870 0 0 {name=xUPPER}
T {LOWER 4-BIT PREFIX} 740 200 0 0 0.58 0.58 {}
T {UPPER 4-BIT EXTENSION} 2090 200 0 0 0.58 0.58 {}
N 650 700 510 700 {lab=A0}
C {devices/lab_pin.sym} 510 700 0 0 {name=lab0160 lab=A0}
N 650 750 510 750 {lab=B0}
C {devices/lab_pin.sym} 510 750 0 0 {name=lab0161 lab=B0}
N 650 800 510 800 {lab=A1}
C {devices/lab_pin.sym} 510 800 0 0 {name=lab0162 lab=A1}
N 650 850 510 850 {lab=B1}
C {devices/lab_pin.sym} 510 850 0 0 {name=lab0163 lab=B1}
N 650 900 510 900 {lab=A2}
C {devices/lab_pin.sym} 510 900 0 0 {name=lab0164 lab=A2}
N 650 950 510 950 {lab=B2}
C {devices/lab_pin.sym} 510 950 0 0 {name=lab0165 lab=B2}
N 650 1000 510 1000 {lab=A3}
C {devices/lab_pin.sym} 510 1000 0 0 {name=lab0166 lab=A3}
N 650 1050 510 1050 {lab=B3}
C {devices/lab_pin.sym} 510 1050 0 0 {name=lab0167 lab=B3}
N 1250 725 1390 725 {lab=S0}
C {devices/lab_pin.sym} 1390 725 0 0 {name=lab0168 lab=S0}
N 1250 780 1390 780 {lab=S1}
C {devices/lab_pin.sym} 1390 780 0 0 {name=lab0169 lab=S1}
N 1250 835 1390 835 {lab=S2}
C {devices/lab_pin.sym} 1390 835 0 0 {name=lab0170 lab=S2}
N 1250 890 1390 890 {lab=S3}
C {devices/lab_pin.sym} 1390 890 0 0 {name=lab0171 lab=S3}
N 1250 945 1390 945 {lab=G3_0}
C {devices/lab_pin.sym} 1390 945 0 0 {name=lab0172 lab=G3_0}
N 1250 1000 1390 1000 {lab=P3_0}
C {devices/lab_pin.sym} 1390 1000 0 0 {name=lab0173 lab=P3_0}
N 950 510 950 395 {lab=VDD}
C {devices/lab_pin.sym} 950 395 0 0 {name=lab0174 lab=VDD}
N 950 1230 950 1345 {lab=GND}
C {devices/lab_pin.sym} 950 1345 0 0 {name=lab0175 lab=GND}
N 2040 649 1900 649 {lab=A4}
C {devices/lab_pin.sym} 1900 649 0 0 {name=lab0176 lab=A4}
N 2040 698 1900 698 {lab=B4}
C {devices/lab_pin.sym} 1900 698 0 0 {name=lab0177 lab=B4}
N 2040 747 1900 747 {lab=A5}
C {devices/lab_pin.sym} 1900 747 0 0 {name=lab0178 lab=A5}
N 2040 796 1900 796 {lab=B5}
C {devices/lab_pin.sym} 1900 796 0 0 {name=lab0179 lab=B5}
N 2040 845 1900 845 {lab=A6}
C {devices/lab_pin.sym} 1900 845 0 0 {name=lab0180 lab=A6}
N 2040 894 1900 894 {lab=B6}
C {devices/lab_pin.sym} 1900 894 0 0 {name=lab0181 lab=B6}
N 2040 943 1900 943 {lab=A7}
C {devices/lab_pin.sym} 1900 943 0 0 {name=lab0182 lab=A7}
N 2040 992 1900 992 {lab=B7}
C {devices/lab_pin.sym} 1900 992 0 0 {name=lab0183 lab=B7}
N 2040 1041 1900 1041 {lab=G3_0}
C {devices/lab_pin.sym} 1900 1041 0 0 {name=lab0184 lab=G3_0}
N 2040 1090 1900 1090 {lab=P3_0}
C {devices/lab_pin.sym} 1900 1090 0 0 {name=lab0185 lab=P3_0}
N 2660 732 2800 732 {lab=S4}
C {devices/lab_pin.sym} 2800 732 0 0 {name=lab0186 lab=S4}
N 2660 787 2800 787 {lab=S5}
C {devices/lab_pin.sym} 2800 787 0 0 {name=lab0187 lab=S5}
N 2660 842 2800 842 {lab=S6}
C {devices/lab_pin.sym} 2800 842 0 0 {name=lab0188 lab=S6}
N 2660 897 2800 897 {lab=S7}
C {devices/lab_pin.sym} 2800 897 0 0 {name=lab0189 lab=S7}
N 2660 952 2800 952 {lab=G7_0}
C {devices/lab_pin.sym} 2800 952 0 0 {name=lab0190 lab=G7_0}
N 2660 1007 2800 1007 {lab=P7_0}
C {devices/lab_pin.sym} 2800 1007 0 0 {name=lab0191 lab=P7_0}
N 2350 530 2350 415 {lab=VDD}
C {devices/lab_pin.sym} 2350 415 0 0 {name=lab0192 lab=VDD}
N 2350 1210 2350 1325 {lab=GND}
C {devices/lab_pin.sym} 2350 1325 0 0 {name=lab0193 lab=GND}
T {EXTERNAL INPUT PORTS} 140 1660 0 0 0.65 0.65 {}
C {devices/ipin.sym} 150 1770 0 0 {name=IP0 lab=A0}
N 150 1770 250 1770 {lab=A0}
C {devices/ipin.sym} 630 1770 0 0 {name=IP1 lab=B0}
N 630 1770 730 1770 {lab=B0}
C {devices/ipin.sym} 1110 1770 0 0 {name=IP2 lab=A1}
N 1110 1770 1210 1770 {lab=A1}
C {devices/ipin.sym} 1590 1770 0 0 {name=IP3 lab=B1}
N 1590 1770 1690 1770 {lab=B1}
C {devices/ipin.sym} 2070 1770 0 0 {name=IP4 lab=A2}
N 2070 1770 2170 1770 {lab=A2}
C {devices/ipin.sym} 2550 1770 0 0 {name=IP5 lab=B2}
N 2550 1770 2650 1770 {lab=B2}
C {devices/ipin.sym} 3030 1770 0 0 {name=IP6 lab=A3}
N 3030 1770 3130 1770 {lab=A3}
C {devices/ipin.sym} 3510 1770 0 0 {name=IP7 lab=B3}
N 3510 1770 3610 1770 {lab=B3}
C {devices/ipin.sym} 150 1865 0 0 {name=IP8 lab=A4}
N 150 1865 250 1865 {lab=A4}
C {devices/ipin.sym} 630 1865 0 0 {name=IP9 lab=B4}
N 630 1865 730 1865 {lab=B4}
C {devices/ipin.sym} 1110 1865 0 0 {name=IP10 lab=A5}
N 1110 1865 1210 1865 {lab=A5}
C {devices/ipin.sym} 1590 1865 0 0 {name=IP11 lab=B5}
N 1590 1865 1690 1865 {lab=B5}
C {devices/ipin.sym} 2070 1865 0 0 {name=IP12 lab=A6}
N 2070 1865 2170 1865 {lab=A6}
C {devices/ipin.sym} 2550 1865 0 0 {name=IP13 lab=B6}
N 2550 1865 2650 1865 {lab=B6}
C {devices/ipin.sym} 3030 1865 0 0 {name=IP14 lab=A7}
N 3030 1865 3130 1865 {lab=A7}
C {devices/ipin.sym} 3510 1865 0 0 {name=IP15 lab=B7}
N 3510 1865 3610 1865 {lab=B7}
T {EXTERNAL SUM / GROUP OUTPUT PORTS} 140 2040 0 0 0.65 0.65 {}
C {devices/opin.sym} 260 2150 0 0 {name=OP0 lab=S0}
N 150 2150 260 2150 {lab=S0}
C {devices/opin.sym} 940 2150 0 0 {name=OP1 lab=S1}
N 830 2150 940 2150 {lab=S1}
C {devices/opin.sym} 1620 2150 0 0 {name=OP2 lab=S2}
N 1510 2150 1620 2150 {lab=S2}
C {devices/opin.sym} 2300 2150 0 0 {name=OP3 lab=S3}
N 2190 2150 2300 2150 {lab=S3}
C {devices/opin.sym} 2980 2150 0 0 {name=OP4 lab=S4}
N 2870 2150 2980 2150 {lab=S4}
C {devices/opin.sym} 260 2245 0 0 {name=OP5 lab=S5}
N 150 2245 260 2245 {lab=S5}
C {devices/opin.sym} 940 2245 0 0 {name=OP6 lab=S6}
N 830 2245 940 2245 {lab=S6}
C {devices/opin.sym} 1620 2245 0 0 {name=OP7 lab=S7}
N 1510 2245 1620 2245 {lab=S7}
C {devices/opin.sym} 2300 2245 0 0 {name=OP8 lab=G7_0}
N 2190 2245 2300 2245 {lab=G7_0}
C {devices/opin.sym} 2980 2245 0 0 {name=OP9 lab=P7_0}
N 2870 2245 2980 2245 {lab=P7_0}
C {devices/iopin.sym} 300 2540 0 0 {name=PP0 lab=VDD}
N 300 2540 410 2540 {lab=VDD}
C {devices/iopin.sym} 1050 2540 0 0 {name=PP1 lab=GND}
N 1050 2540 1160 2540 {lab=GND}
