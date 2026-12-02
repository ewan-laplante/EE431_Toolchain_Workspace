# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: G0; x=95.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: G0"
# terminal G0/Y on locali
box values 29.500um 605.700um 30.100um 606.300um
paint locali
box values 29.620um 605.820um 29.980um 606.180um
paint viali
box values 29.500um 605.700um 30.100um 606.300um
paint metal1
box values 29.620um 605.820um 29.980um 606.180um
paint via1
box values 29.520um 605.720um 30.080um 606.280um
paint metal2
box values 29.700um 605.900um 95.100um 606.100um
paint metal2
box values 94.730um 605.730um 95.270um 606.270um
paint metal2
box values 94.800um 605.800um 95.200um 606.200um
paint via2
box values 94.730um 605.730um 95.270um 606.270um
paint metal3
# terminal P1_and_G0/B on poly
box values 151.920um 507.420um 152.480um 507.980um
paint poly
box values 151.900um 507.400um 152.500um 508.000um
paint locali
box values 152.030um 507.530um 152.370um 507.870um
paint polycont
box values 152.020um 507.520um 152.380um 507.880um
paint viali
box values 151.900um 507.400um 152.500um 508.000um
paint metal1
box values 152.020um 507.520um 152.380um 507.880um
paint via1
box values 151.920um 507.420um 152.480um 507.980um
paint metal2
box values 94.900um 507.600um 152.300um 507.800um
paint metal2
box values 94.730um 507.430um 95.270um 507.970um
paint metal2
box values 94.800um 507.500um 95.200um 507.900um
paint via2
box values 94.730um 507.430um 95.270um 507.970um
paint metal3
# terminal S1/B on poly
box values 157.020um 719.020um 157.580um 719.580um
paint poly
box values 157.000um 719.000um 157.600um 719.600um
paint locali
box values 157.130um 719.130um 157.470um 719.470um
paint polycont
box values 157.120um 719.120um 157.480um 719.480um
paint viali
box values 157.000um 719.000um 157.600um 719.600um
paint metal1
box values 157.120um 719.120um 157.480um 719.480um
paint via1
box values 157.020um 719.020um 157.580um 719.580um
paint metal2
box values 94.900um 719.200um 157.400um 719.400um
paint metal2
box values 94.730um 719.030um 95.270um 719.570um
paint metal2
box values 94.800um 719.100um 95.200um 719.500um
paint via2
box values 94.730um 719.030um 95.270um 719.570um
paint metal3
box values 94.850um 507.550um 95.150um 719.450um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: G0"
quit -noprompt
