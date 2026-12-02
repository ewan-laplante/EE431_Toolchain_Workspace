# Experimental incremental routing: a candidate until proven by DRC + extraction.
# Net: P3; x=465.00um; branch shift=0.00um
load Sklansky_4bit_Routed
select top cell
puts "CANDIDATE_START: P3"
# terminal P3/Y on locali
box values 64.220um 118.120um 64.580um 118.480um
paint viali
box values 64.200um 118.100um 64.600um 118.500um
paint metal1
box values 64.220um 118.120um 64.580um 118.480um
paint via1
box values 64.180um 118.080um 64.620um 118.520um
paint metal2
box values 64.300um 118.200um 465.100um 118.400um
paint metal2
box values 464.730um 118.030um 465.270um 118.570um
paint metal2
box values 464.800um 118.100um 465.200um 118.500um
paint via2
box values 464.730um 118.030um 465.270um 118.570um
paint metal3
# terminal P3_and_G2/A on poly
box values 162.330um 309.530um 162.670um 309.870um
paint polycont
box values 162.320um 309.520um 162.680um 309.880um
paint viali
box values 162.300um 309.500um 162.700um 309.900um
paint metal1
box values 162.320um 309.520um 162.680um 309.880um
paint via1
box values 162.280um 309.480um 162.720um 309.920um
paint metal2
box values 162.400um 309.600um 465.100um 309.800um
paint metal2
box values 464.730um 309.430um 465.270um 309.970um
paint metal2
box values 464.800um 309.500um 465.200um 309.900um
paint via2
box values 464.730um 309.430um 465.270um 309.970um
paint metal3
# terminal P3_2/A on poly
box values 162.330um 409.530um 162.670um 409.870um
paint polycont
box values 162.320um 409.520um 162.680um 409.880um
paint viali
box values 162.300um 409.500um 162.700um 409.900um
paint metal1
box values 162.320um 409.520um 162.680um 409.880um
paint via1
box values 162.280um 409.480um 162.720um 409.920um
paint metal2
box values 162.400um 409.600um 465.100um 409.800um
paint metal2
box values 464.730um 409.430um 465.270um 409.970um
paint metal2
box values 464.800um 409.500um 465.200um 409.900um
paint via2
box values 464.730um 409.430um 465.270um 409.970um
paint metal3
# terminal S3/A on locali
box values 764.020um 716.320um 764.380um 716.680um
paint viali
box values 764.000um 716.300um 764.400um 716.700um
paint metal1
box values 764.020um 716.320um 764.380um 716.680um
paint via1
box values 763.980um 716.280um 764.420um 716.720um
paint metal2
box values 464.900um 716.400um 764.300um 716.600um
paint metal2
box values 464.730um 716.230um 465.270um 716.770um
paint metal2
box values 464.800um 716.300um 465.200um 716.700um
paint via2
box values 464.730um 716.230um 465.270um 716.770um
paint metal3
box values 464.850um 118.150um 465.150um 716.650um
paint metal3
save Sklansky_4bit_Candidate
puts "CANDIDATE_SAVED: P3"
quit -noprompt
