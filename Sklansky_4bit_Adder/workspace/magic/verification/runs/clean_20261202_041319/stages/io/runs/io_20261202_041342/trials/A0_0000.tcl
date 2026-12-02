# Input/output port A0, trial x=-90.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START A0"
# Gate terminal G0/A (on poly)
box values 12.220um 609.420um 12.780um 609.980um
paint poly
box values 12.200um 609.400um 12.800um 610.000um
paint locali
box values 12.330um 609.530um 12.670um 609.870um
paint polycont
box values 12.320um 609.520um 12.680um 609.880um
paint viali
box values 12.200um 609.400um 12.800um 610.000um
paint metal1
box values 12.320um 609.520um 12.680um 609.880um
paint via1
box values 12.220um 609.420um 12.780um 609.980um
paint metal2
box values -90.100um 609.600um 12.600um 609.800um
paint metal2
box values -90.270um 609.430um -89.730um 609.970um
paint metal2
box values -90.200um 609.500um -89.800um 609.900um
paint via2
box values -90.270um 609.430um -89.730um 609.970um
paint metal3
# Gate terminal S0/A (on locali)
box values 13.900um 716.200um 14.500um 716.800um
paint locali
box values 14.020um 716.320um 14.380um 716.680um
paint viali
box values 13.900um 716.200um 14.500um 716.800um
paint metal1
box values 14.020um 716.320um 14.380um 716.680um
paint via1
box values 13.920um 716.220um 14.480um 716.780um
paint metal2
box values -90.100um 716.400um 14.300um 716.600um
paint metal2
box values -90.270um 716.230um -89.730um 716.770um
paint metal2
box values -90.200um 716.300um -89.800um 716.700um
paint via2
box values -90.270um 716.230um -89.730um 716.770um
paint metal3
box values -90.150um 609.550um -89.850um 716.650um
paint metal3
box values -90.650um 662.450um -89.350um 663.750um
paint metal3
box values -90.100um 663.000um -89.900um 663.200um
label A0 center metal3
port A0 make 1 w
port A0 class input
port A0 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED A0"
quit -noprompt
