# Input/output port A2, trial x=-118.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START A2"
# Gate terminal G2/A (on poly)
box values 12.220um 209.420um 12.780um 209.980um
paint poly
box values 12.200um 209.400um 12.800um 210.000um
paint locali
box values 12.330um 209.530um 12.670um 209.870um
paint polycont
box values 12.320um 209.520um 12.680um 209.880um
paint viali
box values 12.200um 209.400um 12.800um 210.000um
paint metal1
box values 12.320um 209.520um 12.680um 209.880um
paint via1
box values 12.220um 209.420um 12.780um 209.980um
paint metal2
box values -118.100um 209.600um 12.600um 209.800um
paint metal2
box values -118.270um 209.430um -117.730um 209.970um
paint metal2
box values -118.200um 209.500um -117.800um 209.900um
paint via2
box values -118.270um 209.430um -117.730um 209.970um
paint metal3
# Gate terminal P2/A (on locali)
box values 13.900um 316.200um 14.500um 316.800um
paint locali
box values 14.020um 316.320um 14.380um 316.680um
paint viali
box values 13.900um 316.200um 14.500um 316.800um
paint metal1
box values 14.020um 316.320um 14.380um 316.680um
paint via1
box values 13.920um 316.220um 14.480um 316.780um
paint metal2
box values -118.100um 316.400um 14.300um 316.600um
paint metal2
box values -118.270um 316.230um -117.730um 316.770um
paint metal2
box values -118.200um 316.300um -117.800um 316.700um
paint via2
box values -118.270um 316.230um -117.730um 316.770um
paint metal3
box values -118.150um 209.550um -117.850um 316.650um
paint metal3
box values -118.650um 262.450um -117.350um 263.750um
paint metal3
box values -118.100um 263.000um -117.900um 263.200um
label A2 center metal3
port A2 make 5 w
port A2 class input
port A2 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED A2"
quit -noprompt
