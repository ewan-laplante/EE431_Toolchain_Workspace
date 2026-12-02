# Input/output port A0, trial x=-90.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START A0"
# Gate terminal G0/A (on poly)
box values 12.330um 609.530um 12.670um 609.870um
paint polycont
box values 12.320um 609.520um 12.680um 609.880um
paint viali
box values 12.300um 609.500um 12.700um 609.900um
paint metal1
box values 12.320um 609.520um 12.680um 609.880um
paint via1
box values 12.280um 609.480um 12.720um 609.920um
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
box values 14.020um 716.320um 14.380um 716.680um
paint viali
box values 14.000um 716.300um 14.400um 716.700um
paint metal1
box values 14.020um 716.320um 14.380um 716.680um
paint via1
box values 13.980um 716.280um 14.420um 716.720um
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
