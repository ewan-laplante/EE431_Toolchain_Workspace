# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: P2; x=265.00um; branch shift=6.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: P2"
# terminal P2/Y on locali
box values 64.100um 318.000um 64.700um 318.600um
paint locali
box values 64.220um 318.120um 64.580um 318.480um
paint viali
box values 64.100um 318.000um 64.700um 318.600um
paint metal1
box values 64.220um 318.120um 64.580um 318.480um
paint via1
box values 64.120um 318.020um 64.680um 318.580um
paint metal2
box values 64.300um 318.200um 64.500um 324.400um
paint metal2
box values 64.300um 324.200um 265.100um 324.400um
paint metal2
box values 264.730um 324.030um 265.270um 324.570um
paint metal2
box values 264.800um 324.100um 265.200um 324.500um
paint via2
box values 264.730um 324.030um 265.270um 324.570um
paint metal3
# terminal P3_2/B on poly
box values 151.920um 407.420um 152.480um 407.980um
paint poly
box values 151.900um 407.400um 152.500um 408.000um
paint locali
box values 152.030um 407.530um 152.370um 407.870um
paint polycont
box values 152.020um 407.520um 152.380um 407.880um
paint viali
box values 151.900um 407.400um 152.500um 408.000um
paint metal1
box values 152.020um 407.520um 152.380um 407.880um
paint via1
box values 151.920um 407.420um 152.480um 407.980um
paint metal2
box values 152.100um 407.600um 152.300um 413.800um
paint metal2
box values 152.100um 413.600um 265.100um 413.800um
paint metal2
box values 264.730um 413.430um 265.270um 413.970um
paint metal2
box values 264.800um 413.500um 265.200um 413.900um
paint via2
box values 264.730um 413.430um 265.270um 413.970um
paint metal3
# terminal P2_and_G1_0/A on poly
box values 462.220um 609.420um 462.780um 609.980um
paint poly
box values 462.200um 609.400um 462.800um 610.000um
paint locali
box values 462.330um 609.530um 462.670um 609.870um
paint polycont
box values 462.320um 609.520um 462.680um 609.880um
paint viali
box values 462.200um 609.400um 462.800um 610.000um
paint metal1
box values 462.320um 609.520um 462.680um 609.880um
paint via1
box values 462.220um 609.420um 462.780um 609.980um
paint metal2
box values 462.400um 609.600um 462.600um 615.800um
paint metal2
box values 264.900um 615.600um 462.600um 615.800um
paint metal2
box values 264.730um 615.430um 265.270um 615.970um
paint metal2
box values 264.800um 615.500um 265.200um 615.900um
paint via2
box values 264.730um 615.430um 265.270um 615.970um
paint metal3
# terminal S2/A on locali
box values 463.900um 716.200um 464.500um 716.800um
paint locali
box values 464.020um 716.320um 464.380um 716.680um
paint viali
box values 463.900um 716.200um 464.500um 716.800um
paint metal1
box values 464.020um 716.320um 464.380um 716.680um
paint via1
box values 463.920um 716.220um 464.480um 716.780um
paint metal2
box values 464.100um 716.400um 464.300um 722.600um
paint metal2
box values 264.900um 722.400um 464.300um 722.600um
paint metal2
box values 264.730um 722.230um 265.270um 722.770um
paint metal2
box values 264.800um 722.300um 265.200um 722.700um
paint via2
box values 264.730um 722.230um 265.270um 722.770um
paint metal3
box values 264.850um 324.150um 265.150um 722.650um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: P2"
quit -noprompt
