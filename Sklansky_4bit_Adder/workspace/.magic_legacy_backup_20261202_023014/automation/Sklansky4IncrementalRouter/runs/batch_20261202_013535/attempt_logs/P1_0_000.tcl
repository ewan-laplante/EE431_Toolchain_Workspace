# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: P1_0; x=240.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: P1_0"
# terminal P1_0/Y on locali
box values 179.620um 605.820um 179.980um 606.180um
paint viali
box values 179.600um 605.800um 180.000um 606.200um
paint metal1
box values 179.620um 605.820um 179.980um 606.180um
paint via1
box values 179.580um 605.780um 180.020um 606.220um
paint metal2
box values 179.700um 605.900um 240.100um 606.100um
paint metal2
box values 239.730um 605.730um 240.270um 606.270um
paint metal2
box values 239.800um 605.800um 240.200um 606.200um
paint via2
box values 239.730um 605.730um 240.270um 606.270um
paint metal3
# terminal P3_0/B on poly
box values 302.030um 607.530um 302.370um 607.870um
paint polycont
box values 302.020um 607.520um 302.380um 607.880um
paint viali
box values 302.000um 607.500um 302.400um 607.900um
paint metal1
box values 302.020um 607.520um 302.380um 607.880um
paint via1
box values 301.980um 607.480um 302.420um 607.920um
paint metal2
box values 239.900um 607.600um 302.300um 607.800um
paint metal2
box values 239.730um 607.430um 240.270um 607.970um
paint metal2
box values 239.800um 607.500um 240.200um 607.900um
paint via2
box values 239.730um 607.430um 240.270um 607.970um
paint metal3
box values 239.850um 605.850um 240.150um 607.850um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: P1_0"
quit -noprompt
