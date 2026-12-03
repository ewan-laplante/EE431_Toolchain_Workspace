v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {4-BIT SKLANSKY PREFIX ADDER | CIRCUITVERSE -> XSCHEM} 100 -360 0 0 1.0 1.0 {}
T {One 4-bit block / no external carry-in / custom SKY130 transistor gate symbols} 100 -270 0 0 0.65 0.65 {}
T {Each labeled wire connects to all wires with the same net name. Power: VDD and GND.} 100 -205 0 0 0.5 0.5 {}
T {STAGE 1: BIT GENERATE / PROPAGATE} 445 20 0 0 0.56 0.56 {}
T {STAGE 2: PREFIX LEVEL 1} 1235 20 0 0 0.56 0.56 {}
T {STAGE 3: PREFIX LEVEL 2} 2025 20 0 0 0.56 0.56 {}
T {STAGE 4: PREFIX LEVEL 3} 2815 20 0 0 0.56 0.56 {}
T {STAGE 5: PREFIX LEVEL 4} 3605 20 0 0 0.56 0.56 {}
T {STAGE 6: FINAL SUM} 4395 20 0 0 0.56 0.56 {}
C {AND.sym} 600 240 0 0 {name=x1}
T {G0} 520 150 0 0 0.45 0.45 {}
N 450 220 300 220 {lab=A0}
C {devices/lab_pin.sym} 300 220 0 0 {name=lp0 lab=A0}
N 450 240 300 240 {lab=B0}
C {devices/lab_pin.sym} 300 240 0 0 {name=lp1 lab=B0}
N 750 220 785 220 {lab=VDD}
N 785 220 785 175 {lab=VDD}
C {devices/lab_pin.sym} 785 175 0 0 {name=lp2 lab=VDD}
N 750 240 950 240 {lab=G0}
C {devices/lab_pin.sym} 950 240 0 0 {name=lp3 lab=G0}
N 750 260 810 260 {lab=GND}
N 810 260 810 305 {lab=GND}
C {devices/lab_pin.sym} 810 305 0 0 {name=lp4 lab=GND}
C {XOR.sym} 600 500 0 0 {name=x2}
T {S0} 520 410 0 0 0.45 0.45 {}
N 450 480 300 480 {lab=A0}
C {devices/lab_pin.sym} 300 480 0 0 {name=lp5 lab=A0}
N 450 500 300 500 {lab=B0}
C {devices/lab_pin.sym} 300 500 0 0 {name=lp6 lab=B0}
N 750 480 785 480 {lab=VDD}
N 785 480 785 435 {lab=VDD}
C {devices/lab_pin.sym} 785 435 0 0 {name=lp7 lab=VDD}
N 750 500 950 500 {lab=S0}
C {devices/lab_pin.sym} 950 500 0 0 {name=lp8 lab=S0}
N 750 520 810 520 {lab=GND}
N 810 520 810 565 {lab=GND}
C {devices/lab_pin.sym} 810 565 0 0 {name=lp9 lab=GND}
C {AND.sym} 600 760 0 0 {name=x3}
T {G1} 520 670 0 0 0.45 0.45 {}
N 450 740 300 740 {lab=A1}
C {devices/lab_pin.sym} 300 740 0 0 {name=lp10 lab=A1}
N 450 760 300 760 {lab=B1}
C {devices/lab_pin.sym} 300 760 0 0 {name=lp11 lab=B1}
N 750 740 785 740 {lab=VDD}
N 785 740 785 695 {lab=VDD}
C {devices/lab_pin.sym} 785 695 0 0 {name=lp12 lab=VDD}
N 750 760 950 760 {lab=G1}
C {devices/lab_pin.sym} 950 760 0 0 {name=lp13 lab=G1}
N 750 780 810 780 {lab=GND}
N 810 780 810 825 {lab=GND}
C {devices/lab_pin.sym} 810 825 0 0 {name=lp14 lab=GND}
C {XOR.sym} 600 1020 0 0 {name=x4}
T {P1} 520 930 0 0 0.45 0.45 {}
N 450 1000 300 1000 {lab=A1}
C {devices/lab_pin.sym} 300 1000 0 0 {name=lp15 lab=A1}
N 450 1020 300 1020 {lab=B1}
C {devices/lab_pin.sym} 300 1020 0 0 {name=lp16 lab=B1}
N 750 1000 785 1000 {lab=VDD}
N 785 1000 785 955 {lab=VDD}
C {devices/lab_pin.sym} 785 955 0 0 {name=lp17 lab=VDD}
N 750 1020 950 1020 {lab=P1}
C {devices/lab_pin.sym} 950 1020 0 0 {name=lp18 lab=P1}
N 750 1040 810 1040 {lab=GND}
N 810 1040 810 1085 {lab=GND}
C {devices/lab_pin.sym} 810 1085 0 0 {name=lp19 lab=GND}
C {AND.sym} 600 1280 0 0 {name=x5}
T {G2} 520 1190 0 0 0.45 0.45 {}
N 450 1260 300 1260 {lab=A2}
C {devices/lab_pin.sym} 300 1260 0 0 {name=lp20 lab=A2}
N 450 1280 300 1280 {lab=B2}
C {devices/lab_pin.sym} 300 1280 0 0 {name=lp21 lab=B2}
N 750 1260 785 1260 {lab=VDD}
N 785 1260 785 1215 {lab=VDD}
C {devices/lab_pin.sym} 785 1215 0 0 {name=lp22 lab=VDD}
N 750 1280 950 1280 {lab=G2}
C {devices/lab_pin.sym} 950 1280 0 0 {name=lp23 lab=G2}
N 750 1300 810 1300 {lab=GND}
N 810 1300 810 1345 {lab=GND}
C {devices/lab_pin.sym} 810 1345 0 0 {name=lp24 lab=GND}
C {XOR.sym} 600 1540 0 0 {name=x6}
T {P2} 520 1450 0 0 0.45 0.45 {}
N 450 1520 300 1520 {lab=A2}
C {devices/lab_pin.sym} 300 1520 0 0 {name=lp25 lab=A2}
N 450 1540 300 1540 {lab=B2}
C {devices/lab_pin.sym} 300 1540 0 0 {name=lp26 lab=B2}
N 750 1520 785 1520 {lab=VDD}
N 785 1520 785 1475 {lab=VDD}
C {devices/lab_pin.sym} 785 1475 0 0 {name=lp27 lab=VDD}
N 750 1540 950 1540 {lab=P2}
C {devices/lab_pin.sym} 950 1540 0 0 {name=lp28 lab=P2}
N 750 1560 810 1560 {lab=GND}
N 810 1560 810 1605 {lab=GND}
C {devices/lab_pin.sym} 810 1605 0 0 {name=lp29 lab=GND}
C {AND.sym} 600 1800 0 0 {name=x7}
T {G3} 520 1710 0 0 0.45 0.45 {}
N 450 1780 300 1780 {lab=A3}
C {devices/lab_pin.sym} 300 1780 0 0 {name=lp30 lab=A3}
N 450 1800 300 1800 {lab=B3}
C {devices/lab_pin.sym} 300 1800 0 0 {name=lp31 lab=B3}
N 750 1780 785 1780 {lab=VDD}
N 785 1780 785 1735 {lab=VDD}
C {devices/lab_pin.sym} 785 1735 0 0 {name=lp32 lab=VDD}
N 750 1800 950 1800 {lab=G3}
C {devices/lab_pin.sym} 950 1800 0 0 {name=lp33 lab=G3}
N 750 1820 810 1820 {lab=GND}
N 810 1820 810 1865 {lab=GND}
C {devices/lab_pin.sym} 810 1865 0 0 {name=lp34 lab=GND}
C {XOR.sym} 600 2060 0 0 {name=x8}
T {P3} 520 1970 0 0 0.45 0.45 {}
N 450 2040 300 2040 {lab=A3}
C {devices/lab_pin.sym} 300 2040 0 0 {name=lp35 lab=A3}
N 450 2060 300 2060 {lab=B3}
C {devices/lab_pin.sym} 300 2060 0 0 {name=lp36 lab=B3}
N 750 2040 785 2040 {lab=VDD}
N 785 2040 785 1995 {lab=VDD}
C {devices/lab_pin.sym} 785 1995 0 0 {name=lp37 lab=VDD}
N 750 2060 950 2060 {lab=P3}
C {devices/lab_pin.sym} 950 2060 0 0 {name=lp38 lab=P3}
N 750 2080 810 2080 {lab=GND}
N 810 2080 810 2125 {lab=GND}
C {devices/lab_pin.sym} 810 2125 0 0 {name=lp39 lab=GND}
C {AND.sym} 1390 240 0 0 {name=x9}
T {P1 & G0} 1310 150 0 0 0.45 0.45 {}
N 1240 220 1090 220 {lab=P1}
C {devices/lab_pin.sym} 1090 220 0 0 {name=lp40 lab=P1}
N 1240 240 1090 240 {lab=G0}
C {devices/lab_pin.sym} 1090 240 0 0 {name=lp41 lab=G0}
N 1540 220 1575 220 {lab=VDD}
N 1575 220 1575 175 {lab=VDD}
C {devices/lab_pin.sym} 1575 175 0 0 {name=lp42 lab=VDD}
N 1540 240 1740 240 {lab=P1_and_G0}
C {devices/lab_pin.sym} 1740 240 0 0 {name=lp43 lab=P1_and_G0}
N 1540 260 1600 260 {lab=GND}
N 1600 260 1600 305 {lab=GND}
C {devices/lab_pin.sym} 1600 305 0 0 {name=lp44 lab=GND}
C {XOR.sym} 1390 500 0 0 {name=x10}
T {S1} 1310 410 0 0 0.45 0.45 {}
N 1240 480 1090 480 {lab=P1}
C {devices/lab_pin.sym} 1090 480 0 0 {name=lp45 lab=P1}
N 1240 500 1090 500 {lab=G0}
C {devices/lab_pin.sym} 1090 500 0 0 {name=lp46 lab=G0}
N 1540 480 1575 480 {lab=VDD}
N 1575 480 1575 435 {lab=VDD}
C {devices/lab_pin.sym} 1575 435 0 0 {name=lp47 lab=VDD}
N 1540 500 1740 500 {lab=S1}
C {devices/lab_pin.sym} 1740 500 0 0 {name=lp48 lab=S1}
N 1540 520 1600 520 {lab=GND}
N 1600 520 1600 565 {lab=GND}
C {devices/lab_pin.sym} 1600 565 0 0 {name=lp49 lab=GND}
C {AND.sym} 1390 760 0 0 {name=x11}
T {P1_0} 1310 670 0 0 0.45 0.45 {}
N 1240 740 1090 740 {lab=P1}
C {devices/lab_pin.sym} 1090 740 0 0 {name=lp50 lab=P1}
N 1240 760 1090 760 {lab=S0}
C {devices/lab_pin.sym} 1090 760 0 0 {name=lp51 lab=S0}
N 1540 740 1575 740 {lab=VDD}
N 1575 740 1575 695 {lab=VDD}
C {devices/lab_pin.sym} 1575 695 0 0 {name=lp52 lab=VDD}
N 1540 760 1740 760 {lab=P1_0}
C {devices/lab_pin.sym} 1740 760 0 0 {name=lp53 lab=P1_0}
N 1540 780 1600 780 {lab=GND}
N 1600 780 1600 825 {lab=GND}
C {devices/lab_pin.sym} 1600 825 0 0 {name=lp54 lab=GND}
C {AND.sym} 1390 1020 0 0 {name=x12}
T {P3 & G2} 1310 930 0 0 0.45 0.45 {}
N 1240 1000 1090 1000 {lab=P3}
C {devices/lab_pin.sym} 1090 1000 0 0 {name=lp55 lab=P3}
N 1240 1020 1090 1020 {lab=G2}
C {devices/lab_pin.sym} 1090 1020 0 0 {name=lp56 lab=G2}
N 1540 1000 1575 1000 {lab=VDD}
N 1575 1000 1575 955 {lab=VDD}
C {devices/lab_pin.sym} 1575 955 0 0 {name=lp57 lab=VDD}
N 1540 1020 1740 1020 {lab=P3_and_G2}
C {devices/lab_pin.sym} 1740 1020 0 0 {name=lp58 lab=P3_and_G2}
N 1540 1040 1600 1040 {lab=GND}
N 1600 1040 1600 1085 {lab=GND}
C {devices/lab_pin.sym} 1600 1085 0 0 {name=lp59 lab=GND}
C {AND.sym} 1390 1280 0 0 {name=x13}
T {P3_2} 1310 1190 0 0 0.45 0.45 {}
N 1240 1260 1090 1260 {lab=P3}
C {devices/lab_pin.sym} 1090 1260 0 0 {name=lp60 lab=P3}
N 1240 1280 1090 1280 {lab=P2}
C {devices/lab_pin.sym} 1090 1280 0 0 {name=lp61 lab=P2}
N 1540 1260 1575 1260 {lab=VDD}
N 1575 1260 1575 1215 {lab=VDD}
C {devices/lab_pin.sym} 1575 1215 0 0 {name=lp62 lab=VDD}
N 1540 1280 1740 1280 {lab=P3_2}
C {devices/lab_pin.sym} 1740 1280 0 0 {name=lp63 lab=P3_2}
N 1540 1300 1600 1300 {lab=GND}
N 1600 1300 1600 1345 {lab=GND}
C {devices/lab_pin.sym} 1600 1345 0 0 {name=lp64 lab=GND}
C {OR.sym} 2180 240 0 0 {name=x14}
T {G1_0} 2100 150 0 0 0.45 0.45 {}
N 2030 220 1880 220 {lab=G1}
C {devices/lab_pin.sym} 1880 220 0 0 {name=lp65 lab=G1}
N 2030 240 1880 240 {lab=P1_and_G0}
C {devices/lab_pin.sym} 1880 240 0 0 {name=lp66 lab=P1_and_G0}
N 2330 220 2365 220 {lab=VDD}
N 2365 220 2365 175 {lab=VDD}
C {devices/lab_pin.sym} 2365 175 0 0 {name=lp67 lab=VDD}
N 2330 240 2530 240 {lab=G1_0}
C {devices/lab_pin.sym} 2530 240 0 0 {name=lp68 lab=G1_0}
N 2330 260 2390 260 {lab=GND}
N 2390 260 2390 305 {lab=GND}
C {devices/lab_pin.sym} 2390 305 0 0 {name=lp69 lab=GND}
C {OR.sym} 2180 500 0 0 {name=x15}
T {G3_2} 2100 410 0 0 0.45 0.45 {}
N 2030 480 1880 480 {lab=G3}
C {devices/lab_pin.sym} 1880 480 0 0 {name=lp70 lab=G3}
N 2030 500 1880 500 {lab=P3_and_G2}
C {devices/lab_pin.sym} 1880 500 0 0 {name=lp71 lab=P3_and_G2}
N 2330 480 2365 480 {lab=VDD}
N 2365 480 2365 435 {lab=VDD}
C {devices/lab_pin.sym} 2365 435 0 0 {name=lp72 lab=VDD}
N 2330 500 2530 500 {lab=G3_2}
C {devices/lab_pin.sym} 2530 500 0 0 {name=lp73 lab=G3_2}
N 2330 520 2390 520 {lab=GND}
N 2390 520 2390 565 {lab=GND}
C {devices/lab_pin.sym} 2390 565 0 0 {name=lp74 lab=GND}
C {AND.sym} 2180 760 0 0 {name=x16}
T {P3_0} 2100 670 0 0 0.45 0.45 {}
N 2030 740 1880 740 {lab=P3_2}
C {devices/lab_pin.sym} 1880 740 0 0 {name=lp75 lab=P3_2}
N 2030 760 1880 760 {lab=P1_0}
C {devices/lab_pin.sym} 1880 760 0 0 {name=lp76 lab=P1_0}
N 2330 740 2365 740 {lab=VDD}
N 2365 740 2365 695 {lab=VDD}
C {devices/lab_pin.sym} 2365 695 0 0 {name=lp77 lab=VDD}
N 2330 760 2530 760 {lab=P3_0}
C {devices/lab_pin.sym} 2530 760 0 0 {name=lp78 lab=P3_0}
N 2330 780 2390 780 {lab=GND}
N 2390 780 2390 825 {lab=GND}
C {devices/lab_pin.sym} 2390 825 0 0 {name=lp79 lab=GND}
C {AND.sym} 2970 240 0 0 {name=x17}
T {P2 & G1_0} 2890 150 0 0 0.45 0.45 {}
N 2820 220 2670 220 {lab=P2}
C {devices/lab_pin.sym} 2670 220 0 0 {name=lp80 lab=P2}
N 2820 240 2670 240 {lab=G1_0}
C {devices/lab_pin.sym} 2670 240 0 0 {name=lp81 lab=G1_0}
N 3120 220 3155 220 {lab=VDD}
N 3155 220 3155 175 {lab=VDD}
C {devices/lab_pin.sym} 3155 175 0 0 {name=lp82 lab=VDD}
N 3120 240 3320 240 {lab=P2_and_G1_0}
C {devices/lab_pin.sym} 3320 240 0 0 {name=lp83 lab=P2_and_G1_0}
N 3120 260 3180 260 {lab=GND}
N 3180 260 3180 305 {lab=GND}
C {devices/lab_pin.sym} 3180 305 0 0 {name=lp84 lab=GND}
C {XOR.sym} 2970 500 0 0 {name=x18}
T {S2} 2890 410 0 0 0.45 0.45 {}
N 2820 480 2670 480 {lab=P2}
C {devices/lab_pin.sym} 2670 480 0 0 {name=lp85 lab=P2}
N 2820 500 2670 500 {lab=G1_0}
C {devices/lab_pin.sym} 2670 500 0 0 {name=lp86 lab=G1_0}
N 3120 480 3155 480 {lab=VDD}
N 3155 480 3155 435 {lab=VDD}
C {devices/lab_pin.sym} 3155 435 0 0 {name=lp87 lab=VDD}
N 3120 500 3320 500 {lab=S2}
C {devices/lab_pin.sym} 3320 500 0 0 {name=lp88 lab=S2}
N 3120 520 3180 520 {lab=GND}
N 3180 520 3180 565 {lab=GND}
C {devices/lab_pin.sym} 3180 565 0 0 {name=lp89 lab=GND}
C {AND.sym} 2970 760 0 0 {name=x19}
T {P3_2 & G1_0} 2890 670 0 0 0.45 0.45 {}
N 2820 740 2670 740 {lab=P3_2}
C {devices/lab_pin.sym} 2670 740 0 0 {name=lp90 lab=P3_2}
N 2820 760 2670 760 {lab=G1_0}
C {devices/lab_pin.sym} 2670 760 0 0 {name=lp91 lab=G1_0}
N 3120 740 3155 740 {lab=VDD}
N 3155 740 3155 695 {lab=VDD}
C {devices/lab_pin.sym} 3155 695 0 0 {name=lp92 lab=VDD}
N 3120 760 3320 760 {lab=P3_2_and_G1_0}
C {devices/lab_pin.sym} 3320 760 0 0 {name=lp93 lab=P3_2_and_G1_0}
N 3120 780 3180 780 {lab=GND}
N 3180 780 3180 825 {lab=GND}
C {devices/lab_pin.sym} 3180 825 0 0 {name=lp94 lab=GND}
C {OR.sym} 3760 240 0 0 {name=x20}
T {G2_0} 3680 150 0 0 0.45 0.45 {}
N 3610 220 3460 220 {lab=G2}
C {devices/lab_pin.sym} 3460 220 0 0 {name=lp95 lab=G2}
N 3610 240 3460 240 {lab=P2_and_G1_0}
C {devices/lab_pin.sym} 3460 240 0 0 {name=lp96 lab=P2_and_G1_0}
N 3910 220 3945 220 {lab=VDD}
N 3945 220 3945 175 {lab=VDD}
C {devices/lab_pin.sym} 3945 175 0 0 {name=lp97 lab=VDD}
N 3910 240 4110 240 {lab=G2_0}
C {devices/lab_pin.sym} 4110 240 0 0 {name=lp98 lab=G2_0}
N 3910 260 3970 260 {lab=GND}
N 3970 260 3970 305 {lab=GND}
C {devices/lab_pin.sym} 3970 305 0 0 {name=lp99 lab=GND}
C {OR.sym} 3760 500 0 0 {name=x21}
T {G3_0} 3680 410 0 0 0.45 0.45 {}
N 3610 480 3460 480 {lab=G3_2}
C {devices/lab_pin.sym} 3460 480 0 0 {name=lp100 lab=G3_2}
N 3610 500 3460 500 {lab=P3_2_and_G1_0}
C {devices/lab_pin.sym} 3460 500 0 0 {name=lp101 lab=P3_2_and_G1_0}
N 3910 480 3945 480 {lab=VDD}
N 3945 480 3945 435 {lab=VDD}
C {devices/lab_pin.sym} 3945 435 0 0 {name=lp102 lab=VDD}
N 3910 500 4110 500 {lab=G3_0}
C {devices/lab_pin.sym} 4110 500 0 0 {name=lp103 lab=G3_0}
N 3910 520 3970 520 {lab=GND}
N 3970 520 3970 565 {lab=GND}
C {devices/lab_pin.sym} 3970 565 0 0 {name=lp104 lab=GND}
C {XOR.sym} 4550 240 0 0 {name=x22}
T {S3} 4470 150 0 0 0.45 0.45 {}
N 4400 220 4250 220 {lab=P3}
C {devices/lab_pin.sym} 4250 220 0 0 {name=lp105 lab=P3}
N 4400 240 4250 240 {lab=G2_0}
C {devices/lab_pin.sym} 4250 240 0 0 {name=lp106 lab=G2_0}
N 4700 220 4735 220 {lab=VDD}
N 4735 220 4735 175 {lab=VDD}
C {devices/lab_pin.sym} 4735 175 0 0 {name=lp107 lab=VDD}
N 4700 240 4900 240 {lab=S3}
C {devices/lab_pin.sym} 4900 240 0 0 {name=lp108 lab=S3}
N 4700 260 4760 260 {lab=GND}
N 4760 260 4760 305 {lab=GND}
C {devices/lab_pin.sym} 4760 305 0 0 {name=lp109 lab=GND}
T {PRIMARY INPUTS} 230 2510 0 0 0.7 0.7 {}
C {devices/ipin.sym} 400 2630 0 0 {name=IP0 lab=A0}
N 400 2630 510 2630 {lab=A0}
C {devices/ipin.sym} 1000 2630 0 0 {name=IP1 lab=B0}
N 1000 2630 1110 2630 {lab=B0}
C {devices/ipin.sym} 1600 2630 0 0 {name=IP2 lab=A1}
N 1600 2630 1710 2630 {lab=A1}
C {devices/ipin.sym} 2200 2630 0 0 {name=IP3 lab=B1}
N 2200 2630 2310 2630 {lab=B1}
C {devices/ipin.sym} 400 2740 0 0 {name=IP4 lab=A2}
N 400 2740 510 2740 {lab=A2}
C {devices/ipin.sym} 1000 2740 0 0 {name=IP5 lab=B2}
N 1000 2740 1110 2740 {lab=B2}
C {devices/ipin.sym} 1600 2740 0 0 {name=IP6 lab=A3}
N 1600 2740 1710 2740 {lab=A3}
C {devices/ipin.sym} 2200 2740 0 0 {name=IP7 lab=B3}
N 2200 2740 2310 2740 {lab=B3}
T {PRIMARY OUTPUTS (G3_0 = Cout for Cin=0)} 3240 2510 0 0 0.7 0.7 {}
C {devices/opin.sym} 3400 2630 0 0 {name=OP0 lab=S0}
N 3280 2630 3400 2630 {lab=S0}
C {devices/opin.sym} 4120 2630 0 0 {name=OP1 lab=S1}
N 4000 2630 4120 2630 {lab=S1}
C {devices/opin.sym} 4840 2630 0 0 {name=OP2 lab=S2}
N 4720 2630 4840 2630 {lab=S2}
C {devices/opin.sym} 3400 2740 0 0 {name=OP3 lab=S3}
N 3280 2740 3400 2740 {lab=S3}
C {devices/opin.sym} 4120 2740 0 0 {name=OP4 lab=G3_0}
N 4000 2740 4120 2740 {lab=G3_0}
C {devices/opin.sym} 4840 2740 0 0 {name=OP5 lab=P3_0}
N 4720 2740 4840 2740 {lab=P3_0}
T {OUT: G3_0 = G3_2 + (P3_2 & G1_0)} 300 3020 0 0 0.62 0.62 {}
T {OUT: P3_0 = (P3 & P2) & (P1 & S0), where S0=P0 when Cin=0} 300 3090 0 0 0.62 0.62 {}

T {HIERARCHICAL POWER PORTS: required for testbench and reusable symbol} 200 3220 0 0 0.60 0.60 {}
C {devices/iopin.sym} 550 3340 0 0 {name=IPVDD lab=VDD}
N 550 3340 720 3340 {lab=VDD}
C {devices/iopin.sym} 1050 3340 0 0 {name=IPGND lab=GND}
N 1050 3340 1220 3340 {lab=GND}
