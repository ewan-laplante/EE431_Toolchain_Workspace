# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: G1_0; x=400.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: G1_0"
# terminal G1_0/Y on locali
box values 337.610um 720.360um 337.970um 720.720um
paint viali
box values 337.590um 720.340um 337.990um 720.740um
paint metal1
box values 337.610um 720.360um 337.970um 720.720um
paint via1
box values 337.570um 720.320um 338.010um 720.760um
paint metal2
box values 337.690um 720.440um 400.100um 720.640um
paint metal2
box values 399.730um 720.270um 400.270um 720.810um
paint metal2
box values 399.800um 720.340um 400.200um 720.740um
paint via2
box values 399.730um 720.270um 400.270um 720.810um
paint metal3
# terminal P2_and_G1_0/B on poly
box values 452.030um 607.530um 452.370um 607.870um
paint polycont
box values 452.020um 607.520um 452.380um 607.880um
paint viali
box values 452.000um 607.500um 452.400um 607.900um
paint metal1
box values 452.020um 607.520um 452.380um 607.880um
paint via1
box values 451.980um 607.480um 452.420um 607.920um
paint metal2
box values 399.900um 607.600um 452.300um 607.800um
paint metal2
box values 399.730um 607.430um 400.270um 607.970um
paint metal2
box values 399.800um 607.500um 400.200um 607.900um
paint via2
box values 399.730um 607.430um 400.270um 607.970um
paint metal3
# terminal S2/B on poly
box values 457.130um 719.130um 457.470um 719.470um
paint polycont
box values 457.120um 719.120um 457.480um 719.480um
paint viali
box values 457.100um 719.100um 457.500um 719.500um
paint metal1
box values 457.120um 719.120um 457.480um 719.480um
paint via1
box values 457.080um 719.080um 457.520um 719.520um
paint metal2
box values 399.900um 719.200um 457.400um 719.400um
paint metal2
box values 399.730um 719.030um 400.270um 719.570um
paint metal2
box values 399.800um 719.100um 400.200um 719.500um
paint via2
box values 399.730um 719.030um 400.270um 719.570um
paint metal3
# terminal P3_2_and_G1_0/B on poly
box values 452.030um 507.530um 452.370um 507.870um
paint polycont
box values 452.020um 507.520um 452.380um 507.880um
paint viali
box values 452.000um 507.500um 452.400um 507.900um
paint metal1
box values 452.020um 507.520um 452.380um 507.880um
paint via1
box values 451.980um 507.480um 452.420um 507.920um
paint metal2
box values 399.900um 507.600um 452.300um 507.800um
paint metal2
box values 399.730um 507.430um 400.270um 507.970um
paint metal2
box values 399.800um 507.500um 400.200um 507.900um
paint via2
box values 399.730um 507.430um 400.270um 507.970um
paint metal3
box values 399.850um 507.550um 400.150um 720.690um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: G1_0"
quit -noprompt
