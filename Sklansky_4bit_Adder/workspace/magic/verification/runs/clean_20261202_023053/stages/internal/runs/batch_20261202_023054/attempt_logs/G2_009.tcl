# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: G2; x=325.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: G2"
# terminal G2/Y on locali
box values 29.620um 205.820um 29.980um 206.180um
paint viali
box values 29.600um 205.800um 30.000um 206.200um
paint metal1
box values 29.620um 205.820um 29.980um 206.180um
paint via1
box values 29.580um 205.780um 30.020um 206.220um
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
box values 152.030um 307.530um 152.370um 307.870um
paint polycont
box values 152.020um 307.520um 152.380um 307.880um
paint viali
box values 152.000um 307.500um 152.400um 307.900um
paint metal1
box values 152.020um 307.520um 152.380um 307.880um
paint via1
box values 151.980um 307.480um 152.420um 307.920um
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
box values 605.750um 712.240um 606.090um 712.580um
paint polycont
box values 605.740um 712.230um 606.100um 712.590um
paint viali
box values 605.720um 712.210um 606.120um 712.610um
paint metal1
box values 605.740um 712.230um 606.100um 712.590um
paint via1
box values 605.700um 712.190um 606.140um 712.630um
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
