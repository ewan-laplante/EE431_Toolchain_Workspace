v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {8-BIT SKLANSKY UPPER EXTENSION | faithful CircuitVerse conversion} 110 -345 0 0 0.83 0.83 {}
T {Inputs: A4..A7, B4..B7, G3_0, P3_0 | outputs: S4..S7, G7_0, P7_0} 110 -258 0 0 0.57 0.57 {}
T {NOTE: G5_0 and G6_0 are logically correct but have non-optimal carry dependencies. See docs/CV_AUDIT.md.} 110 -191 0 0 0.52 0.52 {}
T {All gate nets use Xschem labels. Custom cell VDD/GND pins connect by name.} 110 -130 0 0 0.5 0.5 {}
T {COMPUTE DEPTH 1} 160 10 0 0 0.65 0.65 {}
C {AND.sym} 250 185 0 0 {name=xe01}
T {G4} 150 85 0 0 0.43 0.43 {}
N 100 165 -10 165 {lab=A4}
C {devices/lab_pin.sym} -10 165 0 0 {name=lab0000 lab=A4}
N 100 185 -10 185 {lab=B4}
C {devices/lab_pin.sym} -10 185 0 0 {name=lab0001 lab=B4}
N 400 185 530 185 {lab=G4}
C {devices/lab_pin.sym} 530 185 0 0 {name=lab0002 lab=G4}
N 400 165 435 165 {lab=VDD}
N 435 165 435 115 {lab=VDD}
C {devices/lab_pin.sym} 435 115 0 0 {name=lab0003 lab=VDD}
N 400 205 455 205 {lab=GND}
N 455 205 455 253 {lab=GND}
C {devices/lab_pin.sym} 455 253 0 0 {name=lab0004 lab=GND}
C {AND.sym} 250 425 0 0 {name=xe02}
T {G5} 150 325 0 0 0.43 0.43 {}
N 100 405 -10 405 {lab=A5}
C {devices/lab_pin.sym} -10 405 0 0 {name=lab0005 lab=A5}
N 100 425 -10 425 {lab=B5}
C {devices/lab_pin.sym} -10 425 0 0 {name=lab0006 lab=B5}
N 400 425 530 425 {lab=G5}
C {devices/lab_pin.sym} 530 425 0 0 {name=lab0007 lab=G5}
N 400 405 435 405 {lab=VDD}
N 435 405 435 355 {lab=VDD}
C {devices/lab_pin.sym} 435 355 0 0 {name=lab0008 lab=VDD}
N 400 445 455 445 {lab=GND}
N 455 445 455 493 {lab=GND}
C {devices/lab_pin.sym} 455 493 0 0 {name=lab0009 lab=GND}
C {AND.sym} 250 665 0 0 {name=xe03}
T {G6} 150 565 0 0 0.43 0.43 {}
N 100 645 -10 645 {lab=A6}
C {devices/lab_pin.sym} -10 645 0 0 {name=lab0010 lab=A6}
N 100 665 -10 665 {lab=B6}
C {devices/lab_pin.sym} -10 665 0 0 {name=lab0011 lab=B6}
N 400 665 530 665 {lab=G6}
C {devices/lab_pin.sym} 530 665 0 0 {name=lab0012 lab=G6}
N 400 645 435 645 {lab=VDD}
N 435 645 435 595 {lab=VDD}
C {devices/lab_pin.sym} 435 595 0 0 {name=lab0013 lab=VDD}
N 400 685 455 685 {lab=GND}
N 455 685 455 733 {lab=GND}
C {devices/lab_pin.sym} 455 733 0 0 {name=lab0014 lab=GND}
C {AND.sym} 250 905 0 0 {name=xe04}
T {G7} 150 805 0 0 0.43 0.43 {}
N 100 885 -10 885 {lab=A7}
C {devices/lab_pin.sym} -10 885 0 0 {name=lab0015 lab=A7}
N 100 905 -10 905 {lab=B7}
C {devices/lab_pin.sym} -10 905 0 0 {name=lab0016 lab=B7}
N 400 905 530 905 {lab=G7}
C {devices/lab_pin.sym} 530 905 0 0 {name=lab0017 lab=G7}
N 400 885 435 885 {lab=VDD}
N 435 885 435 835 {lab=VDD}
C {devices/lab_pin.sym} 435 835 0 0 {name=lab0018 lab=VDD}
N 400 925 455 925 {lab=GND}
N 455 925 455 973 {lab=GND}
C {devices/lab_pin.sym} 455 973 0 0 {name=lab0019 lab=GND}
C {XOR.sym} 250 1145 0 0 {name=xe05}
T {P4} 150 1045 0 0 0.43 0.43 {}
N 100 1125 -10 1125 {lab=A4}
C {devices/lab_pin.sym} -10 1125 0 0 {name=lab0020 lab=A4}
N 100 1145 -10 1145 {lab=B4}
C {devices/lab_pin.sym} -10 1145 0 0 {name=lab0021 lab=B4}
N 400 1145 530 1145 {lab=P4}
C {devices/lab_pin.sym} 530 1145 0 0 {name=lab0022 lab=P4}
N 400 1125 435 1125 {lab=VDD}
N 435 1125 435 1075 {lab=VDD}
C {devices/lab_pin.sym} 435 1075 0 0 {name=lab0023 lab=VDD}
N 400 1165 455 1165 {lab=GND}
N 455 1165 455 1213 {lab=GND}
C {devices/lab_pin.sym} 455 1213 0 0 {name=lab0024 lab=GND}
C {XOR.sym} 250 1385 0 0 {name=xe06}
T {P5} 150 1285 0 0 0.43 0.43 {}
N 100 1365 -10 1365 {lab=A5}
C {devices/lab_pin.sym} -10 1365 0 0 {name=lab0025 lab=A5}
N 100 1385 -10 1385 {lab=B5}
C {devices/lab_pin.sym} -10 1385 0 0 {name=lab0026 lab=B5}
N 400 1385 530 1385 {lab=P5}
C {devices/lab_pin.sym} 530 1385 0 0 {name=lab0027 lab=P5}
N 400 1365 435 1365 {lab=VDD}
N 435 1365 435 1315 {lab=VDD}
C {devices/lab_pin.sym} 435 1315 0 0 {name=lab0028 lab=VDD}
N 400 1405 455 1405 {lab=GND}
N 455 1405 455 1453 {lab=GND}
C {devices/lab_pin.sym} 455 1453 0 0 {name=lab0029 lab=GND}
C {XOR.sym} 250 1625 0 0 {name=xe07}
T {P6} 150 1525 0 0 0.43 0.43 {}
N 100 1605 -10 1605 {lab=A6}
C {devices/lab_pin.sym} -10 1605 0 0 {name=lab0030 lab=A6}
N 100 1625 -10 1625 {lab=B6}
C {devices/lab_pin.sym} -10 1625 0 0 {name=lab0031 lab=B6}
N 400 1625 530 1625 {lab=P6}
C {devices/lab_pin.sym} 530 1625 0 0 {name=lab0032 lab=P6}
N 400 1605 435 1605 {lab=VDD}
N 435 1605 435 1555 {lab=VDD}
C {devices/lab_pin.sym} 435 1555 0 0 {name=lab0033 lab=VDD}
N 400 1645 455 1645 {lab=GND}
N 455 1645 455 1693 {lab=GND}
C {devices/lab_pin.sym} 455 1693 0 0 {name=lab0034 lab=GND}
C {XOR.sym} 250 1865 0 0 {name=xe08}
T {P7} 150 1765 0 0 0.43 0.43 {}
N 100 1845 -10 1845 {lab=A7}
C {devices/lab_pin.sym} -10 1845 0 0 {name=lab0035 lab=A7}
N 100 1865 -10 1865 {lab=B7}
C {devices/lab_pin.sym} -10 1865 0 0 {name=lab0036 lab=B7}
N 400 1865 530 1865 {lab=P7}
C {devices/lab_pin.sym} 530 1865 0 0 {name=lab0037 lab=P7}
N 400 1845 435 1845 {lab=VDD}
N 435 1845 435 1795 {lab=VDD}
C {devices/lab_pin.sym} 435 1795 0 0 {name=lab0038 lab=VDD}
N 400 1885 455 1885 {lab=GND}
N 455 1885 455 1933 {lab=GND}
C {devices/lab_pin.sym} 455 1933 0 0 {name=lab0039 lab=GND}
T {COMPUTE DEPTH 2} 970 10 0 0 0.65 0.65 {}
C {AND.sym} 1060 185 0 0 {name=xe09}
T {P5 & G4} 960 85 0 0 0.43 0.43 {}
N 910 165 800 165 {lab=P5}
C {devices/lab_pin.sym} 800 165 0 0 {name=lab0040 lab=P5}
N 910 185 800 185 {lab=G4}
C {devices/lab_pin.sym} 800 185 0 0 {name=lab0041 lab=G4}
N 1210 185 1340 185 {lab=n_AND_04}
C {devices/lab_pin.sym} 1340 185 0 0 {name=lab0042 lab=n_AND_04}
N 1210 165 1245 165 {lab=VDD}
N 1245 165 1245 115 {lab=VDD}
C {devices/lab_pin.sym} 1245 115 0 0 {name=lab0043 lab=VDD}
N 1210 205 1265 205 {lab=GND}
N 1265 205 1265 253 {lab=GND}
C {devices/lab_pin.sym} 1265 253 0 0 {name=lab0044 lab=GND}
C {AND.sym} 1060 425 0 0 {name=xe10}
T {P7 & G6} 960 325 0 0 0.43 0.43 {}
N 910 405 800 405 {lab=P7}
C {devices/lab_pin.sym} 800 405 0 0 {name=lab0045 lab=P7}
N 910 425 800 425 {lab=G6}
C {devices/lab_pin.sym} 800 425 0 0 {name=lab0046 lab=G6}
N 1210 425 1340 425 {lab=n_AND_06}
C {devices/lab_pin.sym} 1340 425 0 0 {name=lab0047 lab=n_AND_06}
N 1210 405 1245 405 {lab=VDD}
N 1245 405 1245 355 {lab=VDD}
C {devices/lab_pin.sym} 1245 355 0 0 {name=lab0048 lab=VDD}
N 1210 445 1265 445 {lab=GND}
N 1265 445 1265 493 {lab=GND}
C {devices/lab_pin.sym} 1265 493 0 0 {name=lab0049 lab=GND}
C {AND.sym} 1060 665 0 0 {name=xe11}
T {P 7:6} 960 565 0 0 0.43 0.43 {}
N 910 645 800 645 {lab=P7}
C {devices/lab_pin.sym} 800 645 0 0 {name=lab0050 lab=P7}
N 910 665 800 665 {lab=P6}
C {devices/lab_pin.sym} 800 665 0 0 {name=lab0051 lab=P6}
N 1210 665 1340 665 {lab=P7_6}
C {devices/lab_pin.sym} 1340 665 0 0 {name=lab0052 lab=P7_6}
N 1210 645 1245 645 {lab=VDD}
N 1245 645 1245 595 {lab=VDD}
C {devices/lab_pin.sym} 1245 595 0 0 {name=lab0053 lab=VDD}
N 1210 685 1265 685 {lab=GND}
N 1265 685 1265 733 {lab=GND}
C {devices/lab_pin.sym} 1265 733 0 0 {name=lab0054 lab=GND}
C {AND.sym} 1060 905 0 0 {name=xe12}
T {P 5:4} 960 805 0 0 0.43 0.43 {}
N 910 885 800 885 {lab=P5}
C {devices/lab_pin.sym} 800 885 0 0 {name=lab0055 lab=P5}
N 910 905 800 905 {lab=P4}
C {devices/lab_pin.sym} 800 905 0 0 {name=lab0056 lab=P4}
N 1210 905 1340 905 {lab=P5_4}
C {devices/lab_pin.sym} 1340 905 0 0 {name=lab0057 lab=P5_4}
N 1210 885 1245 885 {lab=VDD}
N 1245 885 1245 835 {lab=VDD}
C {devices/lab_pin.sym} 1245 835 0 0 {name=lab0058 lab=VDD}
N 1210 925 1265 925 {lab=GND}
N 1265 925 1265 973 {lab=GND}
C {devices/lab_pin.sym} 1265 973 0 0 {name=lab0059 lab=GND}
C {AND.sym} 1060 1145 0 0 {name=xe13}
T {P4 & G 3:0} 960 1045 0 0 0.43 0.43 {}
N 910 1125 800 1125 {lab=P4}
C {devices/lab_pin.sym} 800 1125 0 0 {name=lab0060 lab=P4}
N 910 1145 800 1145 {lab=G3_0}
C {devices/lab_pin.sym} 800 1145 0 0 {name=lab0061 lab=G3_0}
N 1210 1145 1340 1145 {lab=n_AND_11}
C {devices/lab_pin.sym} 1340 1145 0 0 {name=lab0062 lab=n_AND_11}
N 1210 1125 1245 1125 {lab=VDD}
N 1245 1125 1245 1075 {lab=VDD}
C {devices/lab_pin.sym} 1245 1075 0 0 {name=lab0063 lab=VDD}
N 1210 1165 1265 1165 {lab=GND}
N 1265 1165 1265 1213 {lab=GND}
C {devices/lab_pin.sym} 1265 1213 0 0 {name=lab0064 lab=GND}
C {XOR.sym} 1060 1385 0 0 {name=xe14}
T {S4} 960 1285 0 0 0.43 0.43 {}
N 910 1365 800 1365 {lab=P4}
C {devices/lab_pin.sym} 800 1365 0 0 {name=lab0065 lab=P4}
N 910 1385 800 1385 {lab=G3_0}
C {devices/lab_pin.sym} 800 1385 0 0 {name=lab0066 lab=G3_0}
N 1210 1385 1340 1385 {lab=S4}
C {devices/lab_pin.sym} 1340 1385 0 0 {name=lab0067 lab=S4}
N 1210 1365 1245 1365 {lab=VDD}
N 1245 1365 1245 1315 {lab=VDD}
C {devices/lab_pin.sym} 1245 1315 0 0 {name=lab0068 lab=VDD}
N 1210 1405 1265 1405 {lab=GND}
N 1265 1405 1265 1453 {lab=GND}
C {devices/lab_pin.sym} 1265 1453 0 0 {name=lab0069 lab=GND}
T {COMPUTE DEPTH 3} 1780 10 0 0 0.65 0.65 {}
C {AND.sym} 1870 185 0 0 {name=xe15}
T {P 7:4} 1770 85 0 0 0.43 0.43 {}
N 1720 165 1610 165 {lab=P7_6}
C {devices/lab_pin.sym} 1610 165 0 0 {name=lab0070 lab=P7_6}
N 1720 185 1610 185 {lab=P5_4}
C {devices/lab_pin.sym} 1610 185 0 0 {name=lab0071 lab=P5_4}
N 2020 185 2150 185 {lab=P7_4}
C {devices/lab_pin.sym} 2150 185 0 0 {name=lab0072 lab=P7_4}
N 2020 165 2055 165 {lab=VDD}
N 2055 165 2055 115 {lab=VDD}
C {devices/lab_pin.sym} 2055 115 0 0 {name=lab0073 lab=VDD}
N 2020 205 2075 205 {lab=GND}
N 2075 205 2075 253 {lab=GND}
C {devices/lab_pin.sym} 2075 253 0 0 {name=lab0074 lab=GND}
C {OR.sym} 1870 425 0 0 {name=xe16}
T {G 5:4} 1770 325 0 0 0.43 0.43 {}
N 1720 405 1610 405 {lab=G5}
C {devices/lab_pin.sym} 1610 405 0 0 {name=lab0075 lab=G5}
N 1720 425 1610 425 {lab=n_AND_04}
C {devices/lab_pin.sym} 1610 425 0 0 {name=lab0076 lab=n_AND_04}
N 2020 425 2150 425 {lab=G5_4}
C {devices/lab_pin.sym} 2150 425 0 0 {name=lab0077 lab=G5_4}
N 2020 405 2055 405 {lab=VDD}
N 2055 405 2055 355 {lab=VDD}
C {devices/lab_pin.sym} 2055 355 0 0 {name=lab0078 lab=VDD}
N 2020 445 2075 445 {lab=GND}
N 2075 445 2075 493 {lab=GND}
C {devices/lab_pin.sym} 2075 493 0 0 {name=lab0079 lab=GND}
C {OR.sym} 1870 665 0 0 {name=xe17}
T {G 7:6} 1770 565 0 0 0.43 0.43 {}
N 1720 645 1610 645 {lab=G7}
C {devices/lab_pin.sym} 1610 645 0 0 {name=lab0080 lab=G7}
N 1720 665 1610 665 {lab=n_AND_06}
C {devices/lab_pin.sym} 1610 665 0 0 {name=lab0081 lab=n_AND_06}
N 2020 665 2150 665 {lab=G7_6}
C {devices/lab_pin.sym} 2150 665 0 0 {name=lab0082 lab=G7_6}
N 2020 645 2055 645 {lab=VDD}
N 2055 645 2055 595 {lab=VDD}
C {devices/lab_pin.sym} 2055 595 0 0 {name=lab0083 lab=VDD}
N 2020 685 2075 685 {lab=GND}
N 2075 685 2075 733 {lab=GND}
C {devices/lab_pin.sym} 2075 733 0 0 {name=lab0084 lab=GND}
C {OR.sym} 1870 905 0 0 {name=xe18}
T {G 4:0} 1770 805 0 0 0.43 0.43 {}
N 1720 885 1610 885 {lab=G4}
C {devices/lab_pin.sym} 1610 885 0 0 {name=lab0085 lab=G4}
N 1720 905 1610 905 {lab=n_AND_11}
C {devices/lab_pin.sym} 1610 905 0 0 {name=lab0086 lab=n_AND_11}
N 2020 905 2150 905 {lab=G4_0}
C {devices/lab_pin.sym} 2150 905 0 0 {name=lab0087 lab=G4_0}
N 2020 885 2055 885 {lab=VDD}
N 2055 885 2055 835 {lab=VDD}
C {devices/lab_pin.sym} 2055 835 0 0 {name=lab0088 lab=VDD}
N 2020 925 2075 925 {lab=GND}
N 2075 925 2075 973 {lab=GND}
C {devices/lab_pin.sym} 2075 973 0 0 {name=lab0089 lab=GND}
T {COMPUTE DEPTH 4} 2590 10 0 0 0.65 0.65 {}
C {AND.sym} 2680 185 0 0 {name=xe19}
T {P 7:6 & G 5:4} 2580 85 0 0 0.43 0.43 {}
N 2530 165 2420 165 {lab=P7_6}
C {devices/lab_pin.sym} 2420 165 0 0 {name=lab0090 lab=P7_6}
N 2530 185 2420 185 {lab=G5_4}
C {devices/lab_pin.sym} 2420 185 0 0 {name=lab0091 lab=G5_4}
N 2830 185 2960 185 {lab=n_AND_08}
C {devices/lab_pin.sym} 2960 185 0 0 {name=lab0092 lab=n_AND_08}
N 2830 165 2865 165 {lab=VDD}
N 2865 165 2865 115 {lab=VDD}
C {devices/lab_pin.sym} 2865 115 0 0 {name=lab0093 lab=VDD}
N 2830 205 2885 205 {lab=GND}
N 2885 205 2885 253 {lab=GND}
C {devices/lab_pin.sym} 2885 253 0 0 {name=lab0094 lab=GND}
C {AND.sym} 2680 425 0 0 {name=xe20}
T {G 4:0 & P 5:4} 2580 325 0 0 0.43 0.43 {}
N 2530 405 2420 405 {lab=G4_0}
C {devices/lab_pin.sym} 2420 405 0 0 {name=lab0095 lab=G4_0}
N 2530 425 2420 425 {lab=P5_4}
C {devices/lab_pin.sym} 2420 425 0 0 {name=lab0096 lab=P5_4}
N 2830 425 2960 425 {lab=n_AND_12}
C {devices/lab_pin.sym} 2960 425 0 0 {name=lab0097 lab=n_AND_12}
N 2830 405 2865 405 {lab=VDD}
N 2865 405 2865 355 {lab=VDD}
C {devices/lab_pin.sym} 2865 355 0 0 {name=lab0098 lab=VDD}
N 2830 445 2885 445 {lab=GND}
N 2885 445 2885 493 {lab=GND}
C {devices/lab_pin.sym} 2885 493 0 0 {name=lab0099 lab=GND}
C {AND.sym} 2680 665 0 0 {name=xe21}
T {P6 & G 5:4} 2580 565 0 0 0.43 0.43 {}
N 2530 645 2420 645 {lab=P6}
C {devices/lab_pin.sym} 2420 645 0 0 {name=lab0100 lab=P6}
N 2530 665 2420 665 {lab=G5_4}
C {devices/lab_pin.sym} 2420 665 0 0 {name=lab0101 lab=G5_4}
N 2830 665 2960 665 {lab=n_AND_13}
C {devices/lab_pin.sym} 2960 665 0 0 {name=lab0102 lab=n_AND_13}
N 2830 645 2865 645 {lab=VDD}
N 2865 645 2865 595 {lab=VDD}
C {devices/lab_pin.sym} 2865 595 0 0 {name=lab0103 lab=VDD}
N 2830 685 2885 685 {lab=GND}
N 2885 685 2885 733 {lab=GND}
C {devices/lab_pin.sym} 2885 733 0 0 {name=lab0104 lab=GND}
C {AND.sym} 2680 905 0 0 {name=xe22}
T {P 7:4 & G 3:0} 2580 805 0 0 0.43 0.43 {}
N 2530 885 2420 885 {lab=P7_4}
C {devices/lab_pin.sym} 2420 885 0 0 {name=lab0105 lab=P7_4}
N 2530 905 2420 905 {lab=G3_0}
C {devices/lab_pin.sym} 2420 905 0 0 {name=lab0106 lab=G3_0}
N 2830 905 2960 905 {lab=n_AND_14}
C {devices/lab_pin.sym} 2960 905 0 0 {name=lab0107 lab=n_AND_14}
N 2830 885 2865 885 {lab=VDD}
N 2865 885 2865 835 {lab=VDD}
C {devices/lab_pin.sym} 2865 835 0 0 {name=lab0108 lab=VDD}
N 2830 925 2885 925 {lab=GND}
N 2885 925 2885 973 {lab=GND}
C {devices/lab_pin.sym} 2885 973 0 0 {name=lab0109 lab=GND}
C {AND.sym} 2680 1145 0 0 {name=xe23}
T {P 7:0} 2580 1045 0 0 0.43 0.43 {}
N 2530 1125 2420 1125 {lab=P7_4}
C {devices/lab_pin.sym} 2420 1125 0 0 {name=lab0110 lab=P7_4}
N 2530 1145 2420 1145 {lab=P3_0}
C {devices/lab_pin.sym} 2420 1145 0 0 {name=lab0111 lab=P3_0}
N 2830 1145 2960 1145 {lab=P7_0}
C {devices/lab_pin.sym} 2960 1145 0 0 {name=lab0112 lab=P7_0}
N 2830 1125 2865 1125 {lab=VDD}
N 2865 1125 2865 1075 {lab=VDD}
C {devices/lab_pin.sym} 2865 1075 0 0 {name=lab0113 lab=VDD}
N 2830 1165 2885 1165 {lab=GND}
N 2885 1165 2885 1213 {lab=GND}
C {devices/lab_pin.sym} 2885 1213 0 0 {name=lab0114 lab=GND}
C {XOR.sym} 2680 1385 0 0 {name=xe24}
T {S5} 2580 1285 0 0 0.43 0.43 {}
N 2530 1365 2420 1365 {lab=P5}
C {devices/lab_pin.sym} 2420 1365 0 0 {name=lab0115 lab=P5}
N 2530 1385 2420 1385 {lab=G4_0}
C {devices/lab_pin.sym} 2420 1385 0 0 {name=lab0116 lab=G4_0}
N 2830 1385 2960 1385 {lab=S5}
C {devices/lab_pin.sym} 2960 1385 0 0 {name=lab0117 lab=S5}
N 2830 1365 2865 1365 {lab=VDD}
N 2865 1365 2865 1315 {lab=VDD}
C {devices/lab_pin.sym} 2865 1315 0 0 {name=lab0118 lab=VDD}
N 2830 1405 2885 1405 {lab=GND}
N 2885 1405 2885 1453 {lab=GND}
C {devices/lab_pin.sym} 2885 1453 0 0 {name=lab0119 lab=GND}
T {COMPUTE DEPTH 5} 3400 10 0 0 0.65 0.65 {}
C {OR.sym} 3490 185 0 0 {name=xe25}
T {G 7:4} 3390 85 0 0 0.43 0.43 {}
N 3340 165 3230 165 {lab=G7_6}
C {devices/lab_pin.sym} 3230 165 0 0 {name=lab0120 lab=G7_6}
N 3340 185 3230 185 {lab=n_AND_08}
C {devices/lab_pin.sym} 3230 185 0 0 {name=lab0121 lab=n_AND_08}
N 3640 185 3770 185 {lab=G7_4}
C {devices/lab_pin.sym} 3770 185 0 0 {name=lab0122 lab=G7_4}
N 3640 165 3675 165 {lab=VDD}
N 3675 165 3675 115 {lab=VDD}
C {devices/lab_pin.sym} 3675 115 0 0 {name=lab0123 lab=VDD}
N 3640 205 3695 205 {lab=GND}
N 3695 205 3695 253 {lab=GND}
C {devices/lab_pin.sym} 3695 253 0 0 {name=lab0124 lab=GND}
C {OR.sym} 3490 425 0 0 {name=xe26}
T {G 5:0} 3390 325 0 0 0.43 0.43 {}
N 3340 405 3230 405 {lab=G5_4}
C {devices/lab_pin.sym} 3230 405 0 0 {name=lab0125 lab=G5_4}
N 3340 425 3230 425 {lab=n_AND_12}
C {devices/lab_pin.sym} 3230 425 0 0 {name=lab0126 lab=n_AND_12}
N 3640 425 3770 425 {lab=G5_0}
C {devices/lab_pin.sym} 3770 425 0 0 {name=lab0127 lab=G5_0}
N 3640 405 3675 405 {lab=VDD}
N 3675 405 3675 355 {lab=VDD}
C {devices/lab_pin.sym} 3675 355 0 0 {name=lab0128 lab=VDD}
N 3640 445 3695 445 {lab=GND}
N 3695 445 3695 493 {lab=GND}
C {devices/lab_pin.sym} 3695 493 0 0 {name=lab0129 lab=GND}
C {OR.sym} 3490 665 0 0 {name=xe27}
T {G 6:4} 3390 565 0 0 0.43 0.43 {}
N 3340 645 3230 645 {lab=G6}
C {devices/lab_pin.sym} 3230 645 0 0 {name=lab0130 lab=G6}
N 3340 665 3230 665 {lab=n_AND_13}
C {devices/lab_pin.sym} 3230 665 0 0 {name=lab0131 lab=n_AND_13}
N 3640 665 3770 665 {lab=G6_4}
C {devices/lab_pin.sym} 3770 665 0 0 {name=lab0132 lab=G6_4}
N 3640 645 3675 645 {lab=VDD}
N 3675 645 3675 595 {lab=VDD}
C {devices/lab_pin.sym} 3675 595 0 0 {name=lab0133 lab=VDD}
N 3640 685 3695 685 {lab=GND}
N 3695 685 3695 733 {lab=GND}
C {devices/lab_pin.sym} 3695 733 0 0 {name=lab0134 lab=GND}
T {COMPUTE DEPTH 6} 4210 10 0 0 0.65 0.65 {}
C {AND.sym} 4300 185 0 0 {name=xe28}
T {P6 & G 5:0} 4200 85 0 0 0.43 0.43 {}
N 4150 165 4040 165 {lab=P6}
C {devices/lab_pin.sym} 4040 165 0 0 {name=lab0135 lab=P6}
N 4150 185 4040 185 {lab=G5_0}
C {devices/lab_pin.sym} 4040 185 0 0 {name=lab0136 lab=G5_0}
N 4450 185 4580 185 {lab=n_AND_05}
C {devices/lab_pin.sym} 4580 185 0 0 {name=lab0137 lab=n_AND_05}
N 4450 165 4485 165 {lab=VDD}
N 4485 165 4485 115 {lab=VDD}
C {devices/lab_pin.sym} 4485 115 0 0 {name=lab0138 lab=VDD}
N 4450 205 4505 205 {lab=GND}
N 4505 205 4505 253 {lab=GND}
C {devices/lab_pin.sym} 4505 253 0 0 {name=lab0139 lab=GND}
C {OR.sym} 4300 425 0 0 {name=xe29}
T {G 7:0} 4200 325 0 0 0.43 0.43 {}
N 4150 405 4040 405 {lab=G7_4}
C {devices/lab_pin.sym} 4040 405 0 0 {name=lab0140 lab=G7_4}
N 4150 425 4040 425 {lab=n_AND_14}
C {devices/lab_pin.sym} 4040 425 0 0 {name=lab0141 lab=n_AND_14}
N 4450 425 4580 425 {lab=G7_0}
C {devices/lab_pin.sym} 4580 425 0 0 {name=lab0142 lab=G7_0}
N 4450 405 4485 405 {lab=VDD}
N 4485 405 4485 355 {lab=VDD}
C {devices/lab_pin.sym} 4485 355 0 0 {name=lab0143 lab=VDD}
N 4450 445 4505 445 {lab=GND}
N 4505 445 4505 493 {lab=GND}
C {devices/lab_pin.sym} 4505 493 0 0 {name=lab0144 lab=GND}
C {XOR.sym} 4300 665 0 0 {name=xe30}
T {S6} 4200 565 0 0 0.43 0.43 {}
N 4150 645 4040 645 {lab=P6}
C {devices/lab_pin.sym} 4040 645 0 0 {name=lab0145 lab=P6}
N 4150 665 4040 665 {lab=G5_0}
C {devices/lab_pin.sym} 4040 665 0 0 {name=lab0146 lab=G5_0}
N 4450 665 4580 665 {lab=S6}
C {devices/lab_pin.sym} 4580 665 0 0 {name=lab0147 lab=S6}
N 4450 645 4485 645 {lab=VDD}
N 4485 645 4485 595 {lab=VDD}
C {devices/lab_pin.sym} 4485 595 0 0 {name=lab0148 lab=VDD}
N 4450 685 4505 685 {lab=GND}
N 4505 685 4505 733 {lab=GND}
C {devices/lab_pin.sym} 4505 733 0 0 {name=lab0149 lab=GND}
T {COMPUTE DEPTH 7} 5020 10 0 0 0.65 0.65 {}
C {OR.sym} 5110 185 0 0 {name=xe31}
T {G 6:0} 5010 85 0 0 0.43 0.43 {}
N 4960 165 4850 165 {lab=G6_4}
C {devices/lab_pin.sym} 4850 165 0 0 {name=lab0150 lab=G6_4}
N 4960 185 4850 185 {lab=n_AND_05}
C {devices/lab_pin.sym} 4850 185 0 0 {name=lab0151 lab=n_AND_05}
N 5260 185 5390 185 {lab=G6_0}
C {devices/lab_pin.sym} 5390 185 0 0 {name=lab0152 lab=G6_0}
N 5260 165 5295 165 {lab=VDD}
N 5295 165 5295 115 {lab=VDD}
C {devices/lab_pin.sym} 5295 115 0 0 {name=lab0153 lab=VDD}
N 5260 205 5315 205 {lab=GND}
N 5315 205 5315 253 {lab=GND}
C {devices/lab_pin.sym} 5315 253 0 0 {name=lab0154 lab=GND}
T {COMPUTE DEPTH 8} 5830 10 0 0 0.65 0.65 {}
C {XOR.sym} 5920 185 0 0 {name=xe32}
T {S7} 5820 85 0 0 0.43 0.43 {}
N 5770 165 5660 165 {lab=P7}
C {devices/lab_pin.sym} 5660 165 0 0 {name=lab0155 lab=P7}
N 5770 185 5660 185 {lab=G6_0}
C {devices/lab_pin.sym} 5660 185 0 0 {name=lab0156 lab=G6_0}
N 6070 185 6200 185 {lab=S7}
C {devices/lab_pin.sym} 6200 185 0 0 {name=lab0157 lab=S7}
N 6070 165 6105 165 {lab=VDD}
N 6105 165 6105 115 {lab=VDD}
C {devices/lab_pin.sym} 6105 115 0 0 {name=lab0158 lab=VDD}
N 6070 205 6125 205 {lab=GND}
N 6125 205 6125 253 {lab=GND}
C {devices/lab_pin.sym} 6125 253 0 0 {name=lab0159 lab=GND}
T {INPUT / OUTPUT PORTS} 120 2015 0 0 0.7 0.7 {}
C {devices/ipin.sym} 240 2125 0 0 {name=IP0 lab=A4}
N 240 2125 360 2125 {lab=A4}
C {devices/ipin.sym} 1080 2125 0 0 {name=IP1 lab=B4}
N 1080 2125 1200 2125 {lab=B4}
C {devices/ipin.sym} 1920 2125 0 0 {name=IP2 lab=A5}
N 1920 2125 2040 2125 {lab=A5}
C {devices/ipin.sym} 2760 2125 0 0 {name=IP3 lab=B5}
N 2760 2125 2880 2125 {lab=B5}
C {devices/ipin.sym} 3600 2125 0 0 {name=IP4 lab=A6}
N 3600 2125 3720 2125 {lab=A6}
C {devices/ipin.sym} 240 2225 0 0 {name=IP5 lab=B6}
N 240 2225 360 2225 {lab=B6}
C {devices/ipin.sym} 1080 2225 0 0 {name=IP6 lab=A7}
N 1080 2225 1200 2225 {lab=A7}
C {devices/ipin.sym} 1920 2225 0 0 {name=IP7 lab=B7}
N 1920 2225 2040 2225 {lab=B7}
C {devices/ipin.sym} 2760 2225 0 0 {name=IP8 lab=G3_0}
N 2760 2225 2880 2225 {lab=G3_0}
C {devices/ipin.sym} 3600 2225 0 0 {name=IP9 lab=P3_0}
N 3600 2225 3720 2225 {lab=P3_0}
C {devices/opin.sym} 360 2405 0 0 {name=OP0 lab=S4}
N 240 2405 360 2405 {lab=S4}
C {devices/opin.sym} 1460 2405 0 0 {name=OP1 lab=S5}
N 1340 2405 1460 2405 {lab=S5}
C {devices/opin.sym} 2560 2405 0 0 {name=OP2 lab=S6}
N 2440 2405 2560 2405 {lab=S6}
C {devices/opin.sym} 360 2505 0 0 {name=OP3 lab=S7}
N 240 2505 360 2505 {lab=S7}
C {devices/opin.sym} 1460 2505 0 0 {name=OP4 lab=G7_0}
N 1340 2505 1460 2505 {lab=G7_0}
C {devices/opin.sym} 2560 2505 0 0 {name=OP5 lab=P7_0}
N 2440 2505 2560 2505 {lab=P7_0}
C {devices/iopin.sym} 240 2735 0 0 {name=IPVDD lab=VDD}
N 240 2735 360 2735 {lab=VDD}
C {devices/iopin.sym} 1080 2735 0 0 {name=IPGND lab=GND}
N 1080 2735 1200 2735 {lab=GND}
