# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: G2; x=325.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: G2"
# terminal G2/Y on locali
box values 29.500um 205.700um 30.100um 206.300um
paint locali
box values 29.620um 205.820um 29.980um 206.180um
paint viali
box values 29.500um 205.700um 30.100um 206.300um
paint metal1
box values 29.620um 205.820um 29.980um 206.180um
paint via1
box values 29.520um 205.720um 30.080um 206.280um
paint metal2
box values 29.700um 205.900um 325.100um 206.100um
paint metal2
box values 324.730um 205.730um 325.270um 206.270um
paint metal2
box values 324.800um 205.800um 325.200um 206.200um
paint via2
box values 324.730um 205.730um 325.270um 206.270um
paint metal3
# terminal P3_and_G2/B on poly
box values 151.920um 307.420um 152.480um 307.980um
paint poly
box values 151.900um 307.400um 152.500um 308.000um
paint locali
box values 152.030um 307.530um 152.370um 307.870um
paint polycont
box values 152.020um 307.520um 152.380um 307.880um
paint viali
box values 151.900um 307.400um 152.500um 308.000um
paint metal1
box values 152.020um 307.520um 152.380um 307.880um
paint via1
box values 151.920um 307.420um 152.480um 307.980um
paint metal2
box values 152.100um 307.600um 325.100um 307.800um
paint metal2
box values 324.730um 307.430um 325.270um 307.970um
paint metal2
box values 324.800um 307.500um 325.200um 307.900um
paint via2
box values 324.730um 307.430um 325.270um 307.970um
paint metal3
# terminal G2_0/A on poly
box values 605.640um 712.130um 606.200um 712.690um
paint poly
box values 605.620um 712.110um 606.220um 712.710um
paint locali
box values 605.750um 712.240um 606.090um 712.580um
paint polycont
box values 605.740um 712.230um 606.100um 712.590um
paint viali
box values 605.620um 712.110um 606.220um 712.710um
paint metal1
box values 605.740um 712.230um 606.100um 712.590um
paint via1
box values 605.640um 712.130um 606.200um 712.690um
paint metal2
box values 324.900um 712.310um 606.020um 712.510um
paint metal2
box values 324.730um 712.140um 325.270um 712.680um
paint metal2
box values 324.800um 712.210um 325.200um 712.610um
paint via2
box values 324.730um 712.140um 325.270um 712.680um
paint metal3
box values 324.850um 205.850um 325.150um 712.560um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: G2"
quit -noprompt
