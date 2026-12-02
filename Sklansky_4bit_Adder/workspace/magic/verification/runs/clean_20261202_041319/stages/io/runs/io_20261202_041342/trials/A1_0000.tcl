# Input/output port A1, trial x=-104.000um
load Sklansky_4bit_IO_Routed
select top cell
puts "IO_START A1"
# Gate terminal G1/A (on poly)
box values 12.220um 409.420um 12.780um 409.980um
paint poly
box values 12.200um 409.400um 12.800um 410.000um
paint locali
box values 12.330um 409.530um 12.670um 409.870um
paint polycont
box values 12.320um 409.520um 12.680um 409.880um
paint viali
box values 12.200um 409.400um 12.800um 410.000um
paint metal1
box values 12.320um 409.520um 12.680um 409.880um
paint via1
box values 12.220um 409.420um 12.780um 409.980um
paint metal2
box values -104.100um 409.600um 12.600um 409.800um
paint metal2
box values -104.270um 409.430um -103.730um 409.970um
paint metal2
box values -104.200um 409.500um -103.800um 409.900um
paint via2
box values -104.270um 409.430um -103.730um 409.970um
paint metal3
# Gate terminal P1/A (on locali)
box values 13.900um 516.200um 14.500um 516.800um
paint locali
box values 14.020um 516.320um 14.380um 516.680um
paint viali
box values 13.900um 516.200um 14.500um 516.800um
paint metal1
box values 14.020um 516.320um 14.380um 516.680um
paint via1
box values 13.920um 516.220um 14.480um 516.780um
paint metal2
box values -104.100um 516.400um 14.300um 516.600um
paint metal2
box values -104.270um 516.230um -103.730um 516.770um
paint metal2
box values -104.200um 516.300um -103.800um 516.700um
paint via2
box values -104.270um 516.230um -103.730um 516.770um
paint metal3
box values -104.150um 409.550um -103.850um 516.650um
paint metal3
box values -104.650um 462.450um -103.350um 463.750um
paint metal3
box values -104.100um 463.000um -103.900um 463.200um
label A1 center metal3
port A1 make 3 w
port A1 class input
port A1 use signal
save Sklansky_4bit_IO_Candidate
puts "IO_SAVED A1"
quit -noprompt
