# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: S0; x=110.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: S0"
# terminal S0/Y on locali
box values 64.100um 718.000um 64.700um 718.600um
paint locali
box values 64.220um 718.120um 64.580um 718.480um
paint viali
box values 64.100um 718.000um 64.700um 718.600um
paint metal1
box values 64.220um 718.120um 64.580um 718.480um
paint via1
box values 64.120um 718.020um 64.680um 718.580um
paint metal2
box values 64.300um 718.200um 110.100um 718.400um
paint metal2
box values 109.730um 718.030um 110.270um 718.570um
paint metal2
box values 109.800um 718.100um 110.200um 718.500um
paint via2
box values 109.730um 718.030um 110.270um 718.570um
paint metal3
# terminal P1_0/B on poly
box values 151.920um 607.420um 152.480um 607.980um
paint poly
box values 151.900um 607.400um 152.500um 608.000um
paint locali
box values 152.030um 607.530um 152.370um 607.870um
paint polycont
box values 152.020um 607.520um 152.380um 607.880um
paint viali
box values 151.900um 607.400um 152.500um 608.000um
paint metal1
box values 152.020um 607.520um 152.380um 607.880um
paint via1
box values 151.920um 607.420um 152.480um 607.980um
paint metal2
box values 109.900um 607.600um 152.300um 607.800um
paint metal2
box values 109.730um 607.430um 110.270um 607.970um
paint metal2
box values 109.800um 607.500um 110.200um 607.900um
paint via2
box values 109.730um 607.430um 110.270um 607.970um
paint metal3
box values 109.850um 607.550um 110.150um 718.450um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: S0"
quit -noprompt
