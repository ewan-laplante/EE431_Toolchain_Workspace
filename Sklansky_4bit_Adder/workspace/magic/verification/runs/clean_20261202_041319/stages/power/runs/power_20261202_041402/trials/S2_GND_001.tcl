# Experimental power tap: S2/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN S2/GND"
box values 475.220um 701.670um 475.780um 702.230um
paint metal1
box values 475.320um 701.770um 475.680um 702.130um
paint via1
box values 475.200um 701.650um 475.800um 702.250um
paint metal2
box values 475.300um 701.750um 475.700um 702.150um
paint via2
box values 475.160um 701.610um 475.840um 702.290um
paint metal3
box values 475.260um 701.710um 475.740um 702.190um
paint via3
box values 475.060um 701.510um 475.940um 702.390um
paint metal4
box values -250.380um 701.570um 475.880um 702.330um
paint metal4
box values -250.400um 701.550um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED S2/GND"
quit -noprompt
