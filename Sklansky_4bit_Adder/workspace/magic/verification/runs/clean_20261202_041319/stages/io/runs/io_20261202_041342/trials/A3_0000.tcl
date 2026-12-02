# Input/output port A3, trial x=-132.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START A3"
# Gate terminal G3/A (on poly)
box values 12.220um 9.420um 12.780um 9.980um
paint poly
box values 12.200um 9.400um 12.800um 10.000um
paint locali
box values 12.330um 9.530um 12.670um 9.870um
paint polycont
box values 12.320um 9.520um 12.680um 9.880um
paint viali
box values 12.200um 9.400um 12.800um 10.000um
paint metal1
box values 12.320um 9.520um 12.680um 9.880um
paint via1
box values 12.220um 9.420um 12.780um 9.980um
paint metal2
box values -132.100um 9.600um 12.600um 9.800um
paint metal2
box values -132.270um 9.430um -131.730um 9.970um
paint metal2
box values -132.200um 9.500um -131.800um 9.900um
paint via2
box values -132.270um 9.430um -131.730um 9.970um
paint metal3
# Gate terminal P3/A (on locali)
box values 13.900um 116.200um 14.500um 116.800um
paint locali
box values 14.020um 116.320um 14.380um 116.680um
paint viali
box values 13.900um 116.200um 14.500um 116.800um
paint metal1
box values 14.020um 116.320um 14.380um 116.680um
paint via1
box values 13.920um 116.220um 14.480um 116.780um
paint metal2
box values -132.100um 116.400um 14.300um 116.600um
paint metal2
box values -132.270um 116.230um -131.730um 116.770um
paint metal2
box values -132.200um 116.300um -131.800um 116.700um
paint via2
box values -132.270um 116.230um -131.730um 116.770um
paint metal3
box values -132.150um 9.550um -131.850um 116.650um
paint metal3
box values -132.650um 62.450um -131.350um 63.750um
paint metal3
box values -132.100um 63.000um -131.900um 63.200um
label A3 center metal3
port A3 make 7 w
port A3 class input
port A3 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED A3"
quit -noprompt
