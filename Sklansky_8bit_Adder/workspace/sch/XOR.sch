v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N -200 -0 -150 -0 {
lab=#net1}
N -150 -50 -150 -0 {
lab=#net1}
N -150 -50 -130 -50 {
lab=#net1}
N -150 -0 -150 30 {
lab=#net1}
N -150 30 -130 30 {
lab=#net1}
N -500 0 -500 50 {
lab=B}
N -500 50 -130 50 {
lab=B}
N -500 -70 -500 -20 {
lab=A}
N -500 -70 -130 -70 {
lab=A}
N 170 -50 210 -50 {
lab=#net2}
N 210 -50 210 -10 {
lab=#net2}
N 210 -10 240 -10 {
lab=#net2}
N 170 50 210 50 {
lab=#net3}
N 210 10 210 50 {
lab=#net3}
N 210 10 240 10 {
lab=#net3}
N -200 -120 -200 -20 {
lab=VDD}
N -200 -120 170 -120 {
lab=VDD}
N 170 -120 170 -70 {
lab=VDD}
N 170 30 200 30 {
lab=VDD}
N 200 -120 200 30 {
lab=VDD}
N 170 -120 200 -120 {
lab=VDD}
N 20 -150 20 -120 {
lab=VDD}
N 540 -120 540 -10 {
lab=VDD}
N 200 -120 540 -120 {
lab=VDD}
N -200 20 -200 120 {
lab=GND}
N -200 120 170 120 {
lab=GND}
N 170 70 170 120 {
lab=GND}
N 170 -30 190 -30 {
lab=GND}
N 190 -30 190 120 {
lab=GND}
N 170 120 190 120 {
lab=GND}
N 540 30 540 120 {
lab=GND}
N 190 120 540 120 {
lab=GND}
N 20 120 20 140 {
lab=GND}
C {/home/ee431/workspace/NAND/NAND.sym} -350 0 0 0 {name=x1}
C {/home/ee431/workspace/NAND/NAND.sym} 20 -50 0 0 {name=x2}
C {/home/ee431/workspace/NAND/NAND.sym} 20 50 0 0 {name=x3}
C {/home/ee431/workspace/NAND/NAND.sym} 390 10 0 0 {name=x4}
C {ipin.sym} -500 -20 0 0 {name=p1 lab=A
}
C {ipin.sym} -500 0 0 0 {name=p2 lab=B}
C {iopin.sym} 20 -150 0 0 {name=p3 lab=VDD}
C {iopin.sym} 20 140 0 0 {name=p4 lab=GND}
C {opin.sym} 540 10 0 0 {name=p5 lab=Y}
