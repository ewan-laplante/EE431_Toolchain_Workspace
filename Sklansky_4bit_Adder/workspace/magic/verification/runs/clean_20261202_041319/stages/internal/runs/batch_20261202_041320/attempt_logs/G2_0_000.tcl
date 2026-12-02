# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: G2_0; x=700.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: G2_0"
# terminal G2_0/Y on locali
box values 637.490um 720.240um 638.090um 720.840um
paint locali
box values 637.610um 720.360um 637.970um 720.720um
paint viali
box values 637.490um 720.240um 638.090um 720.840um
paint metal1
box values 637.610um 720.360um 637.970um 720.720um
paint via1
box values 637.510um 720.260um 638.070um 720.820um
paint metal2
box values 637.690um 720.440um 700.100um 720.640um
paint metal2
box values 699.730um 720.270um 700.270um 720.810um
paint metal2
box values 699.800um 720.340um 700.200um 720.740um
paint via2
box values 699.730um 720.270um 700.270um 720.810um
paint metal3
# terminal S3/B on poly
box values 757.020um 719.020um 757.580um 719.580um
paint poly
box values 757.000um 719.000um 757.600um 719.600um
paint locali
box values 757.130um 719.130um 757.470um 719.470um
paint polycont
box values 757.120um 719.120um 757.480um 719.480um
paint viali
box values 757.000um 719.000um 757.600um 719.600um
paint metal1
box values 757.120um 719.120um 757.480um 719.480um
paint via1
box values 757.020um 719.020um 757.580um 719.580um
paint metal2
box values 699.900um 719.200um 757.400um 719.400um
paint metal2
box values 699.730um 719.030um 700.270um 719.570um
paint metal2
box values 699.800um 719.100um 700.200um 719.500um
paint via2
box values 699.730um 719.030um 700.270um 719.570um
paint metal3
box values 699.850um 719.150um 700.150um 720.690um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: G2_0"
quit -noprompt
