# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: P3_2; x=320.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: P3_2"
# terminal P3_2/Y on locali
box values 179.620um 405.820um 179.980um 406.180um
paint viali
box values 179.600um 405.800um 180.000um 406.200um
paint metal1
box values 179.620um 405.820um 179.980um 406.180um
paint via1
box values 179.580um 405.780um 180.020um 406.220um
paint metal2
box values 179.700um 405.900um 320.100um 406.100um
paint metal2
box values 319.730um 405.730um 320.270um 406.270um
paint metal2
box values 319.800um 405.800um 320.200um 406.200um
paint via2
box values 319.730um 405.730um 320.270um 406.270um
paint metal3
# terminal P3_0/A on poly
box values 312.330um 609.530um 312.670um 609.870um
paint polycont
box values 312.320um 609.520um 312.680um 609.880um
paint viali
box values 312.300um 609.500um 312.700um 609.900um
paint metal1
box values 312.320um 609.520um 312.680um 609.880um
paint via1
box values 312.280um 609.480um 312.720um 609.920um
paint metal2
box values 312.400um 609.600um 320.100um 609.800um
paint metal2
box values 319.730um 609.430um 320.270um 609.970um
paint metal2
box values 319.800um 609.500um 320.200um 609.900um
paint via2
box values 319.730um 609.430um 320.270um 609.970um
paint metal3
# terminal P3_2_and_G1_0/A on poly
box values 462.330um 509.530um 462.670um 509.870um
paint polycont
box values 462.320um 509.520um 462.680um 509.880um
paint viali
box values 462.300um 509.500um 462.700um 509.900um
paint metal1
box values 462.320um 509.520um 462.680um 509.880um
paint via1
box values 462.280um 509.480um 462.720um 509.920um
paint metal2
box values 319.900um 509.600um 462.600um 509.800um
paint metal2
box values 319.730um 509.430um 320.270um 509.970um
paint metal2
box values 319.800um 509.500um 320.200um 509.900um
paint via2
box values 319.730um 509.430um 320.270um 509.970um
paint metal3
box values 319.850um 405.850um 320.150um 609.850um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: P3_2"
quit -noprompt
