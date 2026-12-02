# Input/output port Cout, trial x=695.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START Cout"
# Gate terminal G3_0/Y (on locali)
box values 637.490um 620.240um 638.090um 620.840um
paint locali
box values 637.610um 620.360um 637.970um 620.720um
paint viali
box values 637.490um 620.240um 638.090um 620.840um
paint metal1
box values 637.610um 620.360um 637.970um 620.720um
paint via1
box values 637.510um 620.260um 638.070um 620.820um
paint metal2
box values 637.690um 620.440um 695.100um 620.640um
paint metal2
box values 694.730um 620.270um 695.270um 620.810um
paint metal2
box values 694.800um 620.340um 695.200um 620.740um
paint via2
box values 694.730um 620.270um 695.270um 620.810um
paint metal3
box values 694.850um 620.390um 695.150um 863.150um
paint metal3
box values 694.350um 862.350um 695.650um 863.650um
paint metal3
box values 694.900um 862.900um 695.100um 863.100um
label Cout center metal3
port Cout make 13 n
port Cout class output
port Cout use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED Cout"
quit -noprompt
