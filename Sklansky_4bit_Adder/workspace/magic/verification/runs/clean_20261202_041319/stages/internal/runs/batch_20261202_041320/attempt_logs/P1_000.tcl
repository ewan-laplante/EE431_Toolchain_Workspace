# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: P1; x=115.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: P1"
# terminal P1/Y on locali
box values 64.100um 518.000um 64.700um 518.600um
paint locali
box values 64.220um 518.120um 64.580um 518.480um
paint viali
box values 64.100um 518.000um 64.700um 518.600um
paint metal1
box values 64.220um 518.120um 64.580um 518.480um
paint via1
box values 64.120um 518.020um 64.680um 518.580um
paint metal2
box values 64.300um 518.200um 115.100um 518.400um
paint metal2
box values 114.730um 518.030um 115.270um 518.570um
paint metal2
box values 114.800um 518.100um 115.200um 518.500um
paint via2
box values 114.730um 518.030um 115.270um 518.570um
paint metal3
# terminal P1_and_G0/A on poly
box values 162.220um 509.420um 162.780um 509.980um
paint poly
box values 162.200um 509.400um 162.800um 510.000um
paint locali
box values 162.330um 509.530um 162.670um 509.870um
paint polycont
box values 162.320um 509.520um 162.680um 509.880um
paint viali
box values 162.200um 509.400um 162.800um 510.000um
paint metal1
box values 162.320um 509.520um 162.680um 509.880um
paint via1
box values 162.220um 509.420um 162.780um 509.980um
paint metal2
box values 114.900um 509.600um 162.600um 509.800um
paint metal2
box values 114.730um 509.430um 115.270um 509.970um
paint metal2
box values 114.800um 509.500um 115.200um 509.900um
paint via2
box values 114.730um 509.430um 115.270um 509.970um
paint metal3
# terminal S1/A on locali
box values 163.900um 716.200um 164.500um 716.800um
paint locali
box values 164.020um 716.320um 164.380um 716.680um
paint viali
box values 163.900um 716.200um 164.500um 716.800um
paint metal1
box values 164.020um 716.320um 164.380um 716.680um
paint via1
box values 163.920um 716.220um 164.480um 716.780um
paint metal2
box values 114.900um 716.400um 164.300um 716.600um
paint metal2
box values 114.730um 716.230um 115.270um 716.770um
paint metal2
box values 114.800um 716.300um 115.200um 716.700um
paint via2
box values 114.730um 716.230um 115.270um 716.770um
paint metal3
# terminal P1_0/A on poly
box values 162.220um 609.420um 162.780um 609.980um
paint poly
box values 162.200um 609.400um 162.800um 610.000um
paint locali
box values 162.330um 609.530um 162.670um 609.870um
paint polycont
box values 162.320um 609.520um 162.680um 609.880um
paint viali
box values 162.200um 609.400um 162.800um 610.000um
paint metal1
box values 162.320um 609.520um 162.680um 609.880um
paint via1
box values 162.220um 609.420um 162.780um 609.980um
paint metal2
box values 114.900um 609.600um 162.600um 609.800um
paint metal2
box values 114.730um 609.430um 115.270um 609.970um
paint metal2
box values 114.800um 609.500um 115.200um 609.900um
paint via2
box values 114.730um 609.430um 115.270um 609.970um
paint metal3
box values 114.850um 509.550um 115.150um 716.650um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: P1"
quit -noprompt
