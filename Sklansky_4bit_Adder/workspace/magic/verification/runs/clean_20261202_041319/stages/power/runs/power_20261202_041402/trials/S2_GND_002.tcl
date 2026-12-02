# Experimental power tap: S2/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN S2/GND"
box values 475.220um 700.770um 475.780um 701.330um
paint metal1
box values 475.320um 700.870um 475.680um 701.230um
paint via1
box values 475.200um 700.750um 475.800um 701.350um
paint metal2
box values 475.300um 700.850um 475.700um 701.250um
paint via2
box values 475.160um 700.710um 475.840um 701.390um
paint metal3
box values 475.260um 700.810um 475.740um 701.290um
paint via3
box values 475.060um 700.610um 475.940um 701.490um
paint metal4
box values -250.380um 700.670um 475.880um 701.430um
paint metal4
box values -250.400um 700.650um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED S2/GND"
quit -noprompt
