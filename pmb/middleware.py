import json
import re
from typing import Any
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

# =========================================================
# DIMENSION TABLES (from pipe_metallic_mdm_v5_fixed.html)
# =========================================================
DIM: dict[str, dict[str, Any]] = {
    '1/8"': {"OD": "10.29mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "1.24mm", "id": "7.81mm"}, "SCH 40": {"wt": "1.73mm", "id": "6.83mm"}, "SCH 80": {"wt": "2.41mm", "id": "5.47mm"}, "STD": {"wt": "1.73mm", "id": "6.83mm"}, "XS": {"wt": "2.41mm", "id": "5.47mm"}}},
    '1/4"': {"OD": "13.72mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "1.65mm", "id": "10.42mm"}, "SCH 40": {"wt": "2.24mm", "id": "9.24mm"}, "SCH 80": {"wt": "3.02mm", "id": "7.68mm"}, "STD": {"wt": "2.24mm", "id": "9.24mm"}, "XS": {"wt": "3.02mm", "id": "7.68mm"}}},
    '3/8"': {"OD": "17.15mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "1.65mm", "id": "13.85mm"}, "SCH 40": {"wt": "2.31mm", "id": "12.53mm"}, "SCH 80": {"wt": "3.20mm", "id": "10.75mm"}, "STD": {"wt": "2.31mm", "id": "12.53mm"}, "XS": {"wt": "3.20mm", "id": "10.75mm"}}},
    '1/2"': {"OD": "21.34mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "2.11mm", "id": "17.12mm"}, "SCH 40": {"wt": "2.77mm", "id": "15.80mm"}, "SCH 80": {"wt": "3.73mm", "id": "13.88mm"}, "SCH 160": {"wt": "4.78mm", "id": "11.78mm"}, "STD": {"wt": "2.77mm", "id": "15.80mm"}, "XS": {"wt": "3.73mm", "id": "13.88mm"}, "XXS": {"wt": "7.47mm", "id": "6.40mm"}}},
    '3/4"': {"OD": "26.67mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "2.11mm", "id": "22.45mm"}, "SCH 40": {"wt": "2.87mm", "id": "20.93mm"}, "SCH 80": {"wt": "3.91mm", "id": "18.85mm"}, "SCH 160": {"wt": "5.56mm", "id": "15.55mm"}, "STD": {"wt": "2.87mm", "id": "20.93mm"}, "XS": {"wt": "3.91mm", "id": "18.85mm"}, "XXS": {"wt": "7.82mm", "id": "11.03mm"}}},
    '1"': {"OD": "33.40mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "2.77mm", "id": "27.86mm"}, "SCH 40": {"wt": "3.38mm", "id": "26.64mm"}, "SCH 80": {"wt": "4.55mm", "id": "24.30mm"}, "SCH 160": {"wt": "6.35mm", "id": "20.70mm"}, "STD": {"wt": "3.38mm", "id": "26.64mm"}, "XS": {"wt": "4.55mm", "id": "24.30mm"}, "XXS": {"wt": "9.09mm", "id": "15.22mm"}}},
    '1-1/4"': {"OD": "42.16mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "2.77mm", "id": "36.62mm"}, "SCH 40": {"wt": "3.56mm", "id": "35.04mm"}, "SCH 80": {"wt": "4.85mm", "id": "32.46mm"}, "SCH 160": {"wt": "6.35mm", "id": "29.46mm"}, "STD": {"wt": "3.56mm", "id": "35.04mm"}, "XS": {"wt": "4.85mm", "id": "32.46mm"}, "XXS": {"wt": "9.70mm", "id": "22.76mm"}}},
    '1-1/2"': {"OD": "48.26mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "2.77mm", "id": "42.72mm"}, "SCH 40": {"wt": "3.68mm", "id": "40.90mm"}, "SCH 80": {"wt": "5.08mm", "id": "38.10mm"}, "SCH 160": {"wt": "7.14mm", "id": "33.98mm"}, "STD": {"wt": "3.68mm", "id": "40.90mm"}, "XS": {"wt": "5.08mm", "id": "38.10mm"}, "XXS": {"wt": "10.15mm", "id": "27.96mm"}}},
    '2"': {"OD": "60.33mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "2.77mm", "id": "54.79mm"}, "SCH 40": {"wt": "3.91mm", "id": "52.51mm"}, "SCH 80": {"wt": "5.54mm", "id": "49.25mm"}, "SCH 160": {"wt": "8.74mm", "id": "42.85mm"}, "STD": {"wt": "3.91mm", "id": "52.51mm"}, "XS": {"wt": "5.54mm", "id": "49.25mm"}, "XXS": {"wt": "11.07mm", "id": "38.19mm"}}},
    '2-1/2"': {"OD": "73.03mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "3.05mm", "id": "66.93mm"}, "SCH 40": {"wt": "5.16mm", "id": "62.71mm"}, "SCH 80": {"wt": "7.01mm", "id": "59.01mm"}, "SCH 160": {"wt": "9.53mm", "id": "53.97mm"}, "STD": {"wt": "5.16mm", "id": "62.71mm"}, "XS": {"wt": "7.01mm", "id": "59.01mm"}, "XXS": {"wt": "14.02mm", "id": "44.99mm"}}},
    '3"': {"OD": "88.90mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "3.05mm", "id": "82.80mm"}, "SCH 40": {"wt": "5.49mm", "id": "77.92mm"}, "SCH 80": {"wt": "7.62mm", "id": "73.66mm"}, "SCH 160": {"wt": "11.13mm", "id": "66.64mm"}, "STD": {"wt": "5.49mm", "id": "77.92mm"}, "XS": {"wt": "7.62mm", "id": "73.66mm"}, "XXS": {"wt": "15.24mm", "id": "58.42mm"}}},
    '3-1/2"': {"OD": "101.60mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "3.05mm", "id": "95.50mm"}, "SCH 40": {"wt": "5.74mm", "id": "90.12mm"}, "SCH 80": {"wt": "8.08mm", "id": "85.44mm"}, "STD": {"wt": "5.74mm", "id": "90.12mm"}, "XS": {"wt": "8.08mm", "id": "85.44mm"}, "XXS": {"wt": "16.15mm", "id": "69.30mm"}}},
    '4"': {"OD": "114.30mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "3.05mm", "id": "108.20mm"}, "SCH 40": {"wt": "6.02mm", "id": "102.26mm"}, "SCH 80": {"wt": "8.56mm", "id": "97.18mm"}, "SCH 120": {"wt": "11.13mm", "id": "92.04mm"}, "SCH 160": {"wt": "13.49mm", "id": "87.32mm"}, "STD": {"wt": "6.02mm", "id": "102.26mm"}, "XS": {"wt": "8.56mm", "id": "97.18mm"}, "XXS": {"wt": "17.12mm", "id": "80.06mm"}}},
    '5"': {"OD": "141.30mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "3.40mm", "id": "134.50mm"}, "SCH 40": {"wt": "6.55mm", "id": "128.20mm"}, "SCH 80": {"wt": "9.53mm", "id": "122.24mm"}, "SCH 120": {"wt": "12.70mm", "id": "115.90mm"}, "SCH 160": {"wt": "15.88mm", "id": "109.54mm"}, "STD": {"wt": "6.55mm", "id": "128.20mm"}, "XS": {"wt": "9.53mm", "id": "122.24mm"}, "XXS": {"wt": "19.05mm", "id": "103.20mm"}}},
    '6"': {"OD": "168.28mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "3.40mm", "id": "161.48mm"}, "SCH 40": {"wt": "7.11mm", "id": "154.06mm"}, "SCH 80": {"wt": "10.97mm", "id": "146.34mm"}, "SCH 120": {"wt": "14.27mm", "id": "139.74mm"}, "SCH 160": {"wt": "18.26mm", "id": "131.76mm"}, "STD": {"wt": "7.11mm", "id": "154.06mm"}, "XS": {"wt": "10.97mm", "id": "146.34mm"}, "XXS": {"wt": "21.95mm", "id": "124.38mm"}}},
    '8"': {"OD": "219.08mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "3.76mm", "id": "211.56mm"}, "SCH 20": {"wt": "6.35mm", "id": "206.38mm"}, "SCH 30": {"wt": "7.04mm", "id": "205.00mm"}, "SCH 40": {"wt": "8.18mm", "id": "202.72mm"}, "SCH 60": {"wt": "10.31mm", "id": "198.46mm"}, "SCH 80": {"wt": "12.70mm", "id": "193.68mm"}, "SCH 100": {"wt": "15.09mm", "id": "188.90mm"}, "SCH 120": {"wt": "18.26mm", "id": "182.56mm"}, "SCH 140": {"wt": "20.62mm", "id": "177.84mm"}, "SCH 160": {"wt": "23.01mm", "id": "173.06mm"}, "STD": {"wt": "8.18mm", "id": "202.72mm"}, "XS": {"wt": "12.70mm", "id": "193.68mm"}, "XXS": {"wt": "22.23mm", "id": "174.62mm"}}},
    '10"': {"OD": "273.05mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "4.19mm", "id": "264.67mm"}, "SCH 20": {"wt": "6.35mm", "id": "260.35mm"}, "SCH 30": {"wt": "7.80mm", "id": "257.45mm"}, "SCH 40": {"wt": "9.27mm", "id": "254.51mm"}, "SCH 60": {"wt": "12.70mm", "id": "247.65mm"}, "SCH 80": {"wt": "15.09mm", "id": "242.87mm"}, "SCH 100": {"wt": "18.26mm", "id": "236.53mm"}, "SCH 120": {"wt": "21.44mm", "id": "230.17mm"}, "SCH 140": {"wt": "25.40mm", "id": "222.25mm"}, "SCH 160": {"wt": "28.58mm", "id": "215.89mm"}, "STD": {"wt": "9.27mm", "id": "254.51mm"}, "XS": {"wt": "12.70mm", "id": "247.65mm"}, "XXS": {"wt": "25.40mm", "id": "222.25mm"}}},
    '12"': {"OD": "323.85mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "4.57mm", "id": "314.71mm"}, "SCH 20": {"wt": "6.35mm", "id": "311.15mm"}, "SCH 30": {"wt": "8.38mm", "id": "307.09mm"}, "SCH 40": {"wt": "10.31mm", "id": "303.23mm"}, "SCH 60": {"wt": "14.27mm", "id": "295.31mm"}, "SCH 80": {"wt": "17.48mm", "id": "288.89mm"}, "SCH 100": {"wt": "21.44mm", "id": "280.97mm"}, "SCH 120": {"wt": "25.40mm", "id": "273.05mm"}, "SCH 140": {"wt": "28.58mm", "id": "266.69mm"}, "SCH 160": {"wt": "33.32mm", "id": "257.21mm"}, "STD": {"wt": "9.53mm", "id": "304.79mm"}, "XS": {"wt": "12.70mm", "id": "298.45mm"}, "XXS": {"wt": "25.40mm", "id": "273.05mm"}}},
    '14"': {"OD": "355.60mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "6.35mm", "id": "342.90mm"}, "SCH 20": {"wt": "7.92mm", "id": "339.76mm"}, "SCH 30": {"wt": "9.53mm", "id": "336.54mm"}, "SCH 40": {"wt": "11.13mm", "id": "333.34mm"}, "SCH 60": {"wt": "15.09mm", "id": "325.42mm"}, "SCH 80": {"wt": "19.05mm", "id": "317.50mm"}, "SCH 100": {"wt": "23.83mm", "id": "307.94mm"}, "SCH 120": {"wt": "27.79mm", "id": "300.02mm"}, "SCH 140": {"wt": "31.75mm", "id": "292.10mm"}, "SCH 160": {"wt": "35.71mm", "id": "284.18mm"}, "STD": {"wt": "9.53mm", "id": "336.54mm"}, "XS": {"wt": "12.70mm", "id": "330.20mm"}}},
    '16"': {"OD": "406.40mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "6.35mm", "id": "393.70mm"}, "SCH 20": {"wt": "7.92mm", "id": "390.56mm"}, "SCH 30": {"wt": "9.53mm", "id": "387.34mm"}, "SCH 40": {"wt": "12.70mm", "id": "381.00mm"}, "SCH 60": {"wt": "16.66mm", "id": "373.08mm"}, "SCH 80": {"wt": "21.44mm", "id": "363.52mm"}, "SCH 100": {"wt": "26.19mm", "id": "354.02mm"}, "SCH 120": {"wt": "30.96mm", "id": "344.48mm"}, "SCH 140": {"wt": "36.53mm", "id": "333.34mm"}, "SCH 160": {"wt": "40.49mm", "id": "325.42mm"}, "STD": {"wt": "9.53mm", "id": "387.34mm"}, "XS": {"wt": "12.70mm", "id": "381.00mm"}}},
    '18"': {"OD": "457.20mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "6.35mm", "id": "444.50mm"}, "SCH 20": {"wt": "7.92mm", "id": "441.36mm"}, "SCH 30": {"wt": "11.13mm", "id": "434.94mm"}, "SCH 40": {"wt": "14.27mm", "id": "428.66mm"}, "SCH 60": {"wt": "19.05mm", "id": "419.10mm"}, "SCH 80": {"wt": "23.83mm", "id": "409.54mm"}, "SCH 100": {"wt": "29.36mm", "id": "398.48mm"}, "SCH 120": {"wt": "34.93mm", "id": "387.34mm"}, "SCH 140": {"wt": "39.67mm", "id": "377.86mm"}, "SCH 160": {"wt": "45.24mm", "id": "366.72mm"}, "STD": {"wt": "9.53mm", "id": "438.14mm"}, "XS": {"wt": "12.70mm", "id": "431.80mm"}}},
    '20"': {"OD": "508.00mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "6.35mm", "id": "495.30mm"}, "SCH 20": {"wt": "9.53mm", "id": "488.94mm"}, "SCH 30": {"wt": "12.70mm", "id": "482.60mm"}, "SCH 40": {"wt": "15.09mm", "id": "477.82mm"}, "SCH 60": {"wt": "20.62mm", "id": "466.76mm"}, "SCH 80": {"wt": "26.19mm", "id": "455.62mm"}, "SCH 100": {"wt": "32.54mm", "id": "442.92mm"}, "SCH 120": {"wt": "38.10mm", "id": "431.80mm"}, "SCH 140": {"wt": "44.45mm", "id": "419.10mm"}, "SCH 160": {"wt": "50.01mm", "id": "407.98mm"}, "STD": {"wt": "9.53mm", "id": "488.94mm"}, "XS": {"wt": "12.70mm", "id": "482.60mm"}}},
    '22"': {"OD": "558.80mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "6.35mm", "id": "546.10mm"}, "SCH 20": {"wt": "9.53mm", "id": "539.74mm"}, "SCH 30": {"wt": "12.70mm", "id": "533.40mm"}, "SCH 60": {"wt": "22.23mm", "id": "514.34mm"}, "SCH 80": {"wt": "28.58mm", "id": "501.64mm"}, "SCH 100": {"wt": "34.93mm", "id": "488.94mm"}, "SCH 120": {"wt": "41.28mm", "id": "476.24mm"}, "SCH 140": {"wt": "47.63mm", "id": "463.54mm"}, "SCH 160": {"wt": "53.98mm", "id": "450.84mm"}, "STD": {"wt": "9.53mm", "id": "539.74mm"}, "XS": {"wt": "12.70mm", "id": "533.40mm"}}},
    '24"': {"OD": "609.60mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "6.35mm", "id": "596.90mm"}, "SCH 20": {"wt": "9.53mm", "id": "590.54mm"}, "SCH 30": {"wt": "14.27mm", "id": "581.06mm"}, "SCH 40": {"wt": "17.48mm", "id": "574.64mm"}, "SCH 60": {"wt": "24.61mm", "id": "560.38mm"}, "SCH 80": {"wt": "30.96mm", "id": "547.68mm"}, "SCH 100": {"wt": "38.89mm", "id": "531.82mm"}, "SCH 120": {"wt": "46.02mm", "id": "517.56mm"}, "SCH 140": {"wt": "52.37mm", "id": "504.86mm"}, "SCH 160": {"wt": "59.54mm", "id": "490.52mm"}, "STD": {"wt": "9.53mm", "id": "590.54mm"}, "XS": {"wt": "12.70mm", "id": "584.20mm"}}},
    '26"': {"OD": "660.40mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "7.92mm", "id": "644.56mm"}, "SCH 20": {"wt": "12.70mm", "id": "635.00mm"}, "STD": {"wt": "9.53mm", "id": "641.34mm"}, "XS": {"wt": "12.70mm", "id": "635.00mm"}}},
    '28"': {"OD": "711.20mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "7.92mm", "id": "695.36mm"}, "SCH 20": {"wt": "12.70mm", "id": "685.80mm"}, "SCH 30": {"wt": "15.88mm", "id": "679.44mm"}, "STD": {"wt": "9.53mm", "id": "692.14mm"}, "XS": {"wt": "12.70mm", "id": "685.80mm"}}},
    '30"': {"OD": "762.00mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "7.92mm", "id": "746.16mm"}, "SCH 20": {"wt": "12.70mm", "id": "736.60mm"}, "SCH 30": {"wt": "15.88mm", "id": "730.24mm"}, "STD": {"wt": "9.53mm", "id": "742.94mm"}, "XS": {"wt": "12.70mm", "id": "736.60mm"}}},
    '32"': {"OD": "812.80mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "7.92mm", "id": "796.96mm"}, "SCH 20": {"wt": "12.70mm", "id": "787.40mm"}, "SCH 30": {"wt": "15.88mm", "id": "781.04mm"}, "SCH 40": {"wt": "17.48mm", "id": "777.84mm"}, "STD": {"wt": "9.53mm", "id": "793.74mm"}, "XS": {"wt": "12.70mm", "id": "787.40mm"}}},
    '34"': {"OD": "863.60mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "7.92mm", "id": "847.76mm"}, "SCH 20": {"wt": "12.70mm", "id": "838.20mm"}, "SCH 30": {"wt": "15.88mm", "id": "831.84mm"}, "SCH 40": {"wt": "17.48mm", "id": "828.64mm"}, "STD": {"wt": "9.53mm", "id": "844.54mm"}, "XS": {"wt": "12.70mm", "id": "838.20mm"}}},
    '36"': {"OD": "914.40mm", "std": "B36.10M", "s": {"SCH 10": {"wt": "7.92mm", "id": "898.56mm"}, "SCH 20": {"wt": "12.70mm", "id": "889.00mm"}, "SCH 30": {"wt": "15.88mm", "id": "882.64mm"}, "SCH 40": {"wt": "19.05mm", "id": "876.30mm"}, "STD": {"wt": "9.53mm", "id": "895.34mm"}, "XS": {"wt": "12.70mm", "id": "889.00mm"}}},
    '42"': {"OD": "1066.80mm", "std": "B36.10M", "s": {"SCH 20": {"wt": "12.70mm", "id": "1041.40mm"}, "SCH 30": {"wt": "15.88mm", "id": "1035.04mm"}, "SCH 40": {"wt": "19.05mm", "id": "1028.70mm"}, "STD": {"wt": "9.53mm", "id": "1047.74mm"}, "XS": {"wt": "12.70mm", "id": "1041.40mm"}}},
    '48"': {"OD": "1219.20mm", "std": "B36.10M", "s": {"STD": {"wt": "9.53mm", "id": "1200.14mm"}, "XS": {"wt": "12.70mm", "id": "1193.80mm"}}},
}

DIM19: dict[str, dict[str, Any]] = {
    '1/8"': {"OD": "10.29mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "0.89mm", "id": "8.51mm"}, "SCH 10S": {"wt": "1.24mm", "id": "7.81mm"}, "SCH 40S": {"wt": "1.73mm", "id": "6.83mm"}, "SCH 80S": {"wt": "2.41mm", "id": "5.47mm"}}},
    '1/4"': {"OD": "13.72mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "1.24mm", "id": "11.24mm"}, "SCH 10S": {"wt": "1.65mm", "id": "10.42mm"}, "SCH 40S": {"wt": "2.24mm", "id": "9.24mm"}, "SCH 80S": {"wt": "3.02mm", "id": "7.68mm"}}},
    '3/8"': {"OD": "17.15mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "1.24mm", "id": "14.67mm"}, "SCH 10S": {"wt": "1.65mm", "id": "13.85mm"}, "SCH 40S": {"wt": "2.31mm", "id": "12.53mm"}, "SCH 80S": {"wt": "3.20mm", "id": "10.75mm"}}},
    '1/2"': {"OD": "21.34mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "1.65mm", "id": "18.04mm"}, "SCH 10S": {"wt": "2.11mm", "id": "17.12mm"}, "SCH 40S": {"wt": "2.77mm", "id": "15.80mm"}, "SCH 80S": {"wt": "3.73mm", "id": "13.88mm"}}},
    '3/4"': {"OD": "26.67mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "1.65mm", "id": "23.37mm"}, "SCH 10S": {"wt": "2.11mm", "id": "22.45mm"}, "SCH 40S": {"wt": "2.87mm", "id": "20.93mm"}, "SCH 80S": {"wt": "3.91mm", "id": "18.85mm"}}},
    '1"': {"OD": "33.40mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "1.65mm", "id": "30.10mm"}, "SCH 10S": {"wt": "2.77mm", "id": "27.86mm"}, "SCH 40S": {"wt": "3.38mm", "id": "26.64mm"}, "SCH 80S": {"wt": "4.55mm", "id": "24.30mm"}}},
    '1-1/4"': {"OD": "42.16mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "1.65mm", "id": "38.86mm"}, "SCH 10S": {"wt": "2.77mm", "id": "36.62mm"}, "SCH 40S": {"wt": "3.56mm", "id": "35.04mm"}, "SCH 80S": {"wt": "4.85mm", "id": "32.46mm"}}},
    '1-1/2"': {"OD": "48.26mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "1.65mm", "id": "44.96mm"}, "SCH 10S": {"wt": "2.77mm", "id": "42.72mm"}, "SCH 40S": {"wt": "3.68mm", "id": "40.90mm"}, "SCH 80S": {"wt": "5.08mm", "id": "38.10mm"}}},
    '2"': {"OD": "60.33mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "1.65mm", "id": "57.03mm"}, "SCH 10S": {"wt": "2.77mm", "id": "54.79mm"}, "SCH 40S": {"wt": "3.91mm", "id": "52.51mm"}, "SCH 80S": {"wt": "5.54mm", "id": "49.25mm"}}},
    '2-1/2"': {"OD": "73.03mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "2.11mm", "id": "68.81mm"}, "SCH 10S": {"wt": "3.05mm", "id": "66.93mm"}, "SCH 40S": {"wt": "5.16mm", "id": "62.71mm"}, "SCH 80S": {"wt": "7.01mm", "id": "59.01mm"}}},
    '3"': {"OD": "88.90mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "2.11mm", "id": "84.68mm"}, "SCH 10S": {"wt": "3.05mm", "id": "82.80mm"}, "SCH 40S": {"wt": "5.49mm", "id": "77.92mm"}, "SCH 80S": {"wt": "7.62mm", "id": "73.66mm"}}},
    '3-1/2"': {"OD": "101.60mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "2.11mm", "id": "97.38mm"}, "SCH 10S": {"wt": "3.05mm", "id": "95.50mm"}, "SCH 40S": {"wt": "5.74mm", "id": "90.12mm"}, "SCH 80S": {"wt": "8.08mm", "id": "85.44mm"}}},
    '4"': {"OD": "114.30mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "2.11mm", "id": "110.08mm"}, "SCH 10S": {"wt": "3.05mm", "id": "108.20mm"}, "SCH 40S": {"wt": "6.02mm", "id": "102.26mm"}, "SCH 80S": {"wt": "8.56mm", "id": "97.18mm"}}},
    '5"': {"OD": "141.30mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "2.77mm", "id": "135.76mm"}, "SCH 10S": {"wt": "3.40mm", "id": "134.50mm"}, "SCH 40S": {"wt": "6.55mm", "id": "128.20mm"}, "SCH 80S": {"wt": "9.53mm", "id": "122.24mm"}}},
    '6"': {"OD": "168.28mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "2.77mm", "id": "162.74mm"}, "SCH 10S": {"wt": "3.40mm", "id": "161.48mm"}, "SCH 40S": {"wt": "7.11mm", "id": "154.06mm"}, "SCH 80S": {"wt": "10.97mm", "id": "146.34mm"}}},
    '8"': {"OD": "219.08mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "2.77mm", "id": "213.54mm"}, "SCH 10S": {"wt": "3.76mm", "id": "211.56mm"}, "SCH 40S": {"wt": "8.18mm", "id": "202.72mm"}, "SCH 80S": {"wt": "12.70mm", "id": "193.68mm"}}},
    '10"': {"OD": "273.05mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "3.40mm", "id": "266.25mm"}, "SCH 10S": {"wt": "4.19mm", "id": "264.67mm"}, "SCH 40S": {"wt": "9.27mm", "id": "254.51mm"}, "SCH 80S": {"wt": "12.70mm", "id": "247.65mm"}}},
    '12"': {"OD": "323.85mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "3.96mm", "id": "315.93mm"}, "SCH 10S": {"wt": "4.57mm", "id": "314.71mm"}, "SCH 40S": {"wt": "9.53mm", "id": "304.79mm"}, "SCH 80S": {"wt": "12.70mm", "id": "298.45mm"}}},
    '14"': {"OD": "355.60mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "3.96mm", "id": "347.68mm"}, "SCH 10S": {"wt": "4.78mm", "id": "346.04mm"}, "SCH 40S": {"wt": "9.53mm", "id": "336.54mm"}, "SCH 80S": {"wt": "12.70mm", "id": "330.20mm"}}},
    '16"': {"OD": "406.40mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "4.19mm", "id": "398.02mm"}, "SCH 10S": {"wt": "4.78mm", "id": "396.84mm"}, "SCH 40S": {"wt": "9.53mm", "id": "387.34mm"}, "SCH 80S": {"wt": "12.70mm", "id": "381.00mm"}}},
    '18"': {"OD": "457.20mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "4.19mm", "id": "448.82mm"}, "SCH 10S": {"wt": "4.78mm", "id": "447.64mm"}, "SCH 40S": {"wt": "9.53mm", "id": "438.14mm"}, "SCH 80S": {"wt": "12.70mm", "id": "431.80mm"}}},
    '20"': {"OD": "508.00mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "4.78mm", "id": "498.44mm"}, "SCH 10S": {"wt": "5.54mm", "id": "496.92mm"}, "SCH 40S": {"wt": "9.53mm", "id": "488.94mm"}, "SCH 80S": {"wt": "12.70mm", "id": "482.60mm"}}},
    '22"': {"OD": "558.80mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "4.78mm", "id": "549.24mm"}, "SCH 10S": {"wt": "5.54mm", "id": "547.72mm"}, "SCH 40S": {"wt": "9.53mm", "id": "539.74mm"}, "SCH 80S": {"wt": "12.70mm", "id": "533.40mm"}}},
    '24"': {"OD": "609.60mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "5.54mm", "id": "598.52mm"}, "SCH 10S": {"wt": "6.35mm", "id": "596.90mm"}, "SCH 40S": {"wt": "9.53mm", "id": "590.54mm"}, "SCH 80S": {"wt": "12.70mm", "id": "584.20mm"}}},
    '30"': {"OD": "762.00mm", "std": "B36.19M", "s": {"SCH 5S": {"wt": "6.35mm", "id": "749.30mm"}, "SCH 10S": {"wt": "7.92mm", "id": "746.16mm"}}},
}

# =========================================================
# HEAT TREATMENT RULES (spec + grade + PSL driven)
# =========================================================
HT_RULES: dict[str, Any] = {
    "A106": {
        "hot": {"value": "NONE", "label": "None Required", "type": "auto", "note": "Hot finished A106 -- no heat treatment required per ASTM A106 (Heat Treatment section)"},
        "cold": {"value": "SR", "label": "Stress Relief (SR)", "type": "hard", "note": "Cold drawn A106 -- heat treat after final cold draw at 1200F (650C) min per ASTM A106"},
        "default": {"value": "NONE", "label": "None Required", "type": "auto", "note": "A106 hot finished -- no HT required. Cold drawn requires heat treatment at 650C min after final draw."},
    },
    "A53": {"value": "NONE", "label": "None Required", "type": "auto", "note": "A53 SMLS/ERW -- no heat treatment required. ERW Gr B weld seam heat treated after welding per A53."},
    "A333": {
        "standard": {"value": "NT", "label": "Normalizing + Tempering (N+T)", "type": "hard", "note": "A333 Gr 3/7/8/9 -- N+T (Gr 8: double N+T or Q+T) per ASTM A333 heat-treatment requirements. Grade-dependent -- verify against your A333 edition."},
        "lowN": {"value": "N", "label": "Normalizing (N)", "type": "auto", "note": "A333 Gr 1 / Gr 6 -- normalized (N+T permitted). Do not force N+T."},
    },
    "A312": {"value": "SA", "label": "Solution Annealing (SA)", "type": "hard", "note": "A312 SS -- solution annealing per ASTM A312 heat-treatment requirements. Welded pipe heat treated after welding."},
    "A358": {"value": "SA", "label": "Solution Annealing (SA)", "type": "hard", "note": "A358 SS EFW -- solution annealed after welding per ASTM A358 (class-dependent)."},
    "A376": {"value": "SA", "label": "Solution Annealing (SA)", "type": "hard", "note": "A376 SS seamless high temp -- solution annealed per ASTM A376."},
    "A335": {
        "standard": {"value": "NT", "label": "Normalizing + Tempering (N+T)", "type": "auto", "note": "A335 alloy steel -- N+T, or full/isothermal anneal for P1-P22 per ASTM A335 Table 2. Select the condition actually ordered."},
        "P91": {"value": "NT-P91", "label": "Normalizing + Tempering -- CRITICAL WINDOW", "type": "hard", "note": "A335 P91/P92/P911 -- N+T mandatory: Normalize 1040-1080C, Temper 730-800C. Tight window -- wrong HT collapses creep properties. PWHT after welding also mandatory."},
    },
    "A790": {"value": "SAWQ", "label": "Solution Annealing + Water Quench (SA+WQ)", "type": "hard", "note": "A790 Duplex -- solution annealed then quenched (water or rapid cooling) per ASTM A790."},
    "A928": {"value": "SAWQ", "label": "Solution Annealing + Water Quench (SA+WQ)", "type": "hard", "note": "A928 Duplex EFW (filler added) -- solution annealed and quenched per ASTM A928."},
    "API5L": {
        "PSL1": {"value": "NONE", "label": "Per delivery condition", "type": "auto", "note": "API 5L PSL1 -- heat treatment per grade and delivery condition (As-rolled, N, Q, M). Specify on PO."},
        "PSL2": {"value": "", "label": "Per delivery condition (N / Q+T / M)", "type": "warn", "note": "API 5L PSL2 -- delivery condition N, Q (Q+T) or M (thermo-mechanical) must be selected per grade/process. Specify suffix on grade (e.g. X65Q, X65M)."},
    },
    "EN10216-2": {
        "N": {"value": "N", "label": "Normalizing (N)", "type": "auto", "note": "EN 10216-2 -- P195GH/P235GH/P265GH/P355GH and 16Mo3 delivered +N (normalized). Confirm against the EN 10216-2 delivery-condition table."},
        "NT": {"value": "NT", "label": "Normalizing + Tempering (N+T)", "type": "hard", "note": "EN 10216-2 -- 13CrMo4-5, 10CrMo9-10, 11CrMo9-10, X10CrMoVNb9-1 delivered +NT (normalized + tempered)."},
    },
    "EN10216-4": {
        "default": {"value": "", "label": "Per grade (N or N+T)", "type": "auto", "note": "EN 10216-4 -- select grade: P215NL/P265NL/P355NL1/P355NL2 are +N; 13MnNi6-3 / 15NiMn6 are +NT."},
        "N": {"value": "N", "label": "Normalizing (N)", "type": "auto", "note": "EN 10216-4 -- P215NL/P265NL/P355NL1/P355NL2 delivered +N (normalized); low-temp toughness comes from the NL chemistry."},
        "NT": {"value": "NT", "label": "Normalizing + Tempering (N+T)", "type": "hard", "note": "EN 10216-4 -- 13MnNi6-3 and 15NiMn6 delivered +NT (normalized + tempered)."},
    },
    "EN10216-5": {"value": "SA", "label": "Solution Annealing (SA)", "type": "hard", "note": "EN 10216-5 SS seamless -- solution annealed (+AT) mandatory."},
    "B619": {"value": "SA", "label": "Solution Annealing (SA)", "type": "hard", "note": "B619 Nickel alloy welded -- annealed / solution annealed per grade (ASTM B619)."},
    "B622": {"value": "SA", "label": "Solution Annealing (SA)", "type": "hard", "note": "B622 Nickel alloy seamless -- annealed / solution annealed per grade (ASTM B622)."},
    "A671": {"value": "SR", "label": "Stress Relief (SR)", "type": "auto", "note": "A671 CS EFW -- heat treatment depends on Class (1x as-welded, 2x stress-relieved, 3x normalized). Class is not captured on this form -- verify per purchaser requirement."},
    "A672": {"value": "SR", "label": "Stress Relief (SR)", "type": "auto", "note": "A672 CS EFW -- heat treatment depends on Class (1x as-welded, 2x stress-relieved, 3x normalized). Class is not captured on this form -- verify per purchaser requirement."},
}


def get_ht_rule(spec: str, grade: str = "", psl: str = "", mfg: str = "") -> dict[str, Any] | None:
    rule = HT_RULES.get(spec)
    if not rule:
        return None
    if spec == "A335":
        return rule["P91"] if grade in ("P91", "P92", "P911") else rule["standard"]
    if spec == "A333":
        return rule["lowN"] if grade in ("Gr 1", "Gr 6") else rule["standard"]
    if spec == "API5L":
        return rule["PSL2"] if psl == "PSL2" else rule["PSL1"]
    if spec == "EN10216-2":
        return rule["NT"] if grade in ("13CrMo4-5", "10CrMo9-10", "11CrMo9-10", "X10CrMoVNb9-1") else rule["N"]
    if spec == "EN10216-4":
        if grade in ("P215NL", "P265NL", "P355NL1", "P355NL2"):
            return rule["N"]
        if grade in ("13MnNi6-3", "15NiMn6"):
            return rule["NT"]
        return rule["default"]
    if spec == "A106":
        return rule["default"]
    return rule if "value" in rule else rule.get("default", rule)


# =========================================================
# TEST & CERTIFICATION RULES (service driven)
# =========================================================
TEST_RULES: dict[str, dict[str, Any]] = {
    "GEN": {
        "mandatory": [{"label": "Hydrostatic Test", "type": "m"}],
        "cert": "31",
        "certLabel": "EN 10204 3.1",
        "note": "General service -- standard hydrostatic test per material spec.",
    },
    "SOUR": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "HIC Test (NACE TM0284)", "type": "m"},
            {"label": "SSC Test (NACE TM0177)", "type": "m"},
            {"label": "Hardness Survey (HRC max 22)", "type": "m"},
            {"label": "PWHT Verification", "type": "m"},
            {"label": "CVN Impact Test", "type": "m"},
        ],
        "cert": "32",
        "certLabel": "EN 10204 3.2",
        "note": "Sour service (H2S) -- NACE MR0175/ISO 15156-2 governs material and hardness (HRC max 22 in body and weld). HIC/SSC testing, CVN, PWHT verification and 3.2 cert are project / ISO 3183 Annex H practice rather than MR0175 clauses.",
    },
    "LT": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "CVN Impact Test at design temp", "type": "m"},
            {"label": "Tensile Test", "type": "m"},
        ],
        "cert": "31",
        "certLabel": "EN 10204 3.1",
        "note": "Low temperature service -- CVN impact test at the minimum design temperature mandatory per ASME B31.3 Fig 323.2.2 and ASTM A333.",
    },
    "HT": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "Elevated Temp Tensile Test", "type": "m"},
            {"label": "Hardness Test", "type": "m"},
        ],
        "cert": "31",
        "certLabel": "EN 10204 3.1",
        "note": "High temperature service -- elevated temp tensile and hardness verification required per ASME B31.1 / A106 requirements.",
    },
    "H2": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "Hardness Survey (HB max 250)", "type": "m"},
            {"label": "Carbon Equivalent (CE) Verification", "type": "m"},
            {"label": "Fracture Toughness (CTOD/J)", "type": "m"},
            {"label": "UT -- Full Body Examination", "type": "m"},
        ],
        "cert": "32",
        "certLabel": "EN 10204 3.2",
        "note": "Hydrogen service (B31.12) -- HB must not exceed 250. CE less than 0.43 mandatory. Fracture toughness required. Nelson curves (API RP 941) apply only to high-temperature hydrogen attack (refinery H2 service above about 200 deg C), not to ambient-temperature gaseous H2 piping.",
    },
    "FIRE": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "Visual and Dimensional Inspection", "type": "m"},
        ],
        "cert": "31",
        "certLabel": "EN 10204 3.1",
        "note": "Fire protection service (NFPA 13/14) -- hydrostatic test and dimensional compliance per NFPA 13.",
    },
    "REFRIG": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "Leak Test (Pneumatic)", "type": "m"},
        ],
        "cert": "31",
        "certLabel": "EN 10204 3.1",
        "note": "Refrigeration service (ASME B31.5) -- both hydrostatic and leak/pneumatic test required.",
    },
    "WATER": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "NSF 61 / Potability Certification", "type": "m"},
        ],
        "cert": "22",
        "certLabel": "EN 10204 2.2",
        "note": "Potable water service -- NSF 61 or equivalent potability certification mandatory alongside hydrostatic test.",
    },
    "NUCLEAR": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "Radiographic Test (RT) -- Full Weld", "type": "m"},
            {"label": "Ultrasonic Test (UT) -- Full Body", "type": "m"},
            {"label": "PMI -- Positive Material Identification", "type": "m"},
            {"label": "CVN Impact Test", "type": "m"},
            {"label": "PWHT Verification", "type": "m"},
            {"label": "Heat and Lot Traceability", "type": "m"},
        ],
        "cert": "32",
        "certLabel": "EN 10204 3.2",
        "note": "Nuclear service (ASME Section III / RCC-M) -- all 7 tests mandatory. Full traceability to heat and lot required. No exceptions.",
    },
    "OFFSHORE": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "CVN Impact Test", "type": "m"},
            {"label": "CTOD -- Fracture Toughness", "type": "m"},
            {"label": "AUT -- Automated UT Weld", "type": "m"},
            {"label": "Hardness Survey", "type": "m"},
            {"label": "Sour Service Tests if H2S present", "type": "s"},
        ],
        "cert": "32",
        "certLabel": "EN 10204 3.2",
        "note": "Offshore / subsea service (DNV-ST-F101) -- CVN, CTOD, and AUT weld mandatory. If H2S is present in service fluid, add NACE sour service tests. EN 10204 3.2 mandatory.",
    },
    "CRYO": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "CVN Impact Test at min. design metal temperature", "type": "m"},
            {"label": "Tensile Test at Cryogenic Temp", "type": "m"},
            {"label": "Radiographic Test (RT)", "type": "m"},
        ],
        "cert": "32",
        "certLabel": "EN 10204 3.2",
        "note": "Cryogenic service (LNG about -162 deg C, LN2 -196 deg C) -- impact testing at minimum design metal temperature per ASME B31.3 para. 323.2 / EN 13480-2; austenitic SS is exempt where B31.3 Table 323.2.2 conditions are met. A333 Gr 8 (9% Ni) or austenitic SS typically specified.",
    },
    "CO2": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "Corrosion Rate Evaluation", "type": "m"},
            {"label": "Hardness Survey", "type": "m"},
        ],
        "cert": "31",
        "certLabel": "EN 10204 3.1",
        "note": "CO2 service (ISO 27913) -- internal corrosion evaluation required. Corrosion inhibitor compatibility verification recommended.",
    },
    "HF": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "Hardness Survey (HB max 200)", "type": "m"},
            {"label": "Carbon Content Verification", "type": "m"},
            {"label": "PMI", "type": "m"},
        ],
        "cert": "32",
        "certLabel": "EN 10204 3.2",
        "note": "HF Acid service (API RP 751) -- hardness HB must not exceed 200. Carbon steel with controlled chemistry. Strict material traceability required.",
    },
    "AMINE": {
        "mandatory": [
            {"label": "Hydrostatic Test", "type": "m"},
            {"label": "PWHT Verification", "type": "m"},
            {"label": "Hardness Survey", "type": "m"},
        ],
        "cert": "31",
        "certLabel": "EN 10204 3.1",
        "note": "Amine service (API RP 945) -- PWHT mandatory for CS welds to prevent stress corrosion cracking. Hardness control required.",
    },
}

# =========================================================
# GRADE LOVs, LENGTH RANGES & DESIGN STANDARD RULES
# =========================================================
GRADES: dict[str, list[str]] = {
    "A106": ["Gr A", "Gr B", "Gr C"],
    "A53": ["Gr A", "Gr B"],
    "A333": ["Gr 1", "Gr 3", "Gr 6", "Gr 7", "Gr 8", "Gr 9"],
    "A524": ["Gr I", "Gr II"],
    "A671": ["Gr CC60", "Gr CF65", "Gr CF70", "Gr CF65W", "Gr CF70W"],
    "A672": ["Gr A45", "Gr B60", "Gr B65", "Gr C65", "Gr C70"],
    "A312": ["TP304", "TP304L", "TP304H", "TP316", "TP316L", "TP316H", "TP317", "TP317L", "TP321", "TP321H", "TP347", "TP347H", "TP348", "TP310S"],
    "A358": ["Gr 304", "Gr 304L", "Gr 316", "Gr 316L", "Gr 317L", "Gr 321", "Gr 347"],
    "A376": ["TP304H", "TP316H", "TP321H", "TP347H"],
    "A335": ["P1", "P2", "P5", "P5b", "P5c", "P9", "P11", "P12", "P15", "P21", "P22", "P91", "P92", "P911"],
    "A790": ["UNS S31803 (Duplex 2205)", "UNS S32205 (Duplex 2205)", "UNS S32550 (Super Duplex)", "UNS S32750 (Super Duplex 2507)", "UNS S32760 (Super Duplex Zeron 100)", "UNS S32101 (Lean Duplex)"],
    "A928": ["UNS S31803", "UNS S32205", "UNS S32750"],
    "B619": ["UNS N06625 (Alloy 625)", "UNS N08825 (Alloy 825)", "UNS N06022 (Alloy C-22)", "UNS N10276 (Alloy C-276)", "UNS N06059 (Alloy 59)"],
    "B622": ["UNS N06625 (Alloy 625)", "UNS N08825 (Alloy 825)", "UNS N10276 (Alloy C-276)", "UNS N06455 (Alloy C-4)", "UNS N06200 (Alloy C-2000)"],
    "B161": ["UNS N02200 (Nickel 200)", "UNS N02201 (Nickel 201)"],
    "B165": ["UNS N04400 (Monel 400)"],
    "B167": ["UNS N06600 (Alloy 600)", "UNS N06601 (Alloy 601)"],
    "API5L": ["Gr B", "X42", "X46", "X52", "X56", "X60", "X65", "X70", "X80"],
    "EN10216-1": ["P195TR1", "P195TR2", "P235TR1", "P235TR2", "P265TR1", "P265TR2"],
    "EN10216-2": ["P195GH", "P235GH", "P265GH", "P355GH", "16Mo3", "13CrMo4-5", "10CrMo9-10", "11CrMo9-10", "X10CrMoVNb9-1"],
    "EN10216-4": ["P215NL", "P265NL", "P355NL1", "P355NL2", "13MnNi6-3", "15NiMn6"],
    "EN10216-5": ["1.4301 (304)", "1.4306 (304L)", "1.4307 (304L)", "1.4401 (316)", "1.4404 (316L)", "1.4432 (316L)", "1.4435 (316L)", "1.4571 (316Ti)", "1.4462 (Duplex 2205)"],
    "EN10217-2": ["P235GH TC1", "P265GH TC1", "P355GH TC1", "P355GH TC2", "16Mo3 TC1", "16Mo3 TC2", "13CrMo4-5 TC2", "10CrMo9-10 TC2"],
    "EN10208-2": ["L245NB", "L245MB", "L290NB", "L290MB", "L360NB", "L360MB", "L415NB", "L415MB", "L450NB", "L450MB", "L485NB", "L485MB"],
    "B280": ["C12200 -- ACR Grade"],
    "B88": ["Type K -- Hardest Wall", "Type L -- Medium Wall", "Type M -- Thin Wall", "Type DWV"],
}

LEN_RANGE: dict[str, dict[str, str]] = {
    "A106": {"SRL": "4.8-7.3 m per ASTM A106", "DRL": "10.7-13.4 m (min avg 35 ft) per ASTM A106", "FIX6": "6 m fixed -- specify on PO", "FIX12": "12 m fixed -- specify on PO", "CUT": "As specified +/-6 mm", "APPROX": "As specified +/-500 mm"},
    "A53": {"SRL": "4.8-7.3 m per ASTM A53", "DRL": "10.7-13.4 m per ASTM A53", "FIX6": "6 m fixed", "FIX12": "12 m fixed", "CUT": "As specified", "APPROX": "As specified +/-500 mm"},
    "A333": {"SRL": "4.8-7.3 m", "DRL": "10.7-13.4 m", "FIX6": "6 m fixed", "FIX12": "12 m fixed", "CUT": "As specified"},
    "A312": {"SRL": "4.8-7.3 m (mill practice)", "DRL": "9.1-13.7 m (mill practice)", "FIX6": "6 m standard SS stock", "FIX12": "12 m SS stock", "CUT": "As specified +/-6 mm -- critical for SS fabrication"},
    "A335": {"SRL": "4.8-7.3 m", "DRL": "10.7-13.4 m", "FIX6": "6 m fixed", "FIX12": "12 m fixed", "CUT": "As specified"},
    "A790": {"SRL": "4.8-7.3 m", "DRL": "9.1-13.7 m", "FIX6": "6 m standard Duplex stock", "CUT": "As specified +/-6 mm"},
    "A928": {"SRL": "4.8-7.3 m", "DRL": "9.1-13.7 m", "FIX6": "6 m", "CUT": "As specified"},
    "A358": {"SRL": "4.8-7.3 m", "DRL": "9.1-13.7 m", "FIX6": "6 m standard large bore SS", "CUT": "As specified"},
    "B622": {"SRL": "4.8-7.3 m (Nickel alloy mill)", "FIX6": "6 m", "CUT": "As specified"},
    "API5L": {"SRL": "R1: up to 8.19 m per API 5L Table 12", "DRL": "R2: 8.19-14.63 m / R3: 11.58-14.63 m", "FIX6": "6 m fixed", "FIX12": "12 m fixed", "FIX18": "18 m -- large bore SAW by agreement", "APPROX": "Per API 5L Table 12 +/-500 mm"},
    "EN10216-1": {"SRL": "4.8-12 m (mill practice)", "FIX6": "6 m", "FIX12": "12 m", "CUT": "Per EN 10216 Table 7 tolerance"},
    "EN10216-2": {"SRL": "4.8-12 m", "FIX6": "6 m", "FIX12": "12 m", "CUT": "Per EN 10216 Table 7"},
    "EN10216-4": {"SRL": "4.8-12 m", "FIX6": "6 m", "FIX12": "12 m", "CUT": "Per EN 10216 Table 7"},
    "EN10217-2": {"SRL": "6-12 m", "FIX6": "6 m", "FIX12": "12 m", "CUT": "Per EN 10217 tolerance table"},
    "EN10208-2": {"SRL": "8-12 m typical", "DRL": "12-18 m large bore SAW", "FIX12": "12 m standard", "FIX18": "18 m large bore by agreement", "APPROX": "+/-500 mm"},
    "DEFAULT": {"SRL": "4.8-7.3 m (mill practice)", "DRL": "9.1-13.7 m (mill practice)", "FIX6": "6 m", "FIX12": "12 m", "CUT": "As specified", "APPROX": "As specified"},
}

DS_RULES: dict[str, dict[str, Any]] = {
    "A106": {"warn": ["B31.12"], "warnMsg": {"B31.12": "A106 under B31.12 -- CE less than 0.43 and Material Performance Factor (Hf) required."}, "lock": ["DNVF101", "ISO13623", "EN14161", "AWWA", "NFPA13"], "lockMsg": "A106 not applicable for pipeline/offshore/fire/water standards."},
    "A53": {"warn": ["B31.8", "B31.12"], "warnMsg": {"B31.8": "A53 under B31.8 limited to gathering/distribution only.", "B31.12": "A53 under B31.12 -- apply Hf factor and CE restriction."}, "lock": ["DNVF101", "ISO13623", "EN14161", "EN13480"], "lockMsg": "A53 not applicable for offshore, international pipeline, or European industrial piping."},
    "A333": {"warn": ["B31.4", "B31.8"], "warnMsg": {"B31.4": "A333 low-temp spec -- verify service temp envelope.", "B31.8": "A333 applicable to low-temp gathering lines only."}, "lock": ["DNVF101"], "lockMsg": "A333 not used for offshore/subsea -- use API 5L for DNV-ST-F101."},
    "A312": {"warn": ["B31.1"], "warnMsg": {"B31.1": "A312 under B31.1 -- limited use, verify allowable stress and JE factor."}, "lock": ["B31.4", "B31.8", "DNVF101", "ISO13623", "EN14161", "AWWA", "NFPA13"], "lockMsg": "A312 SS not applicable for pipeline, offshore, fire, or water standards."},
    "A335": {"lock": ["B31.4", "B31.8", "B31.5", "B31.9", "DNVF101", "ISO13623", "EN14161", "AWWA", "NFPA13", "RCCM"], "lockMsg": "A335 alloy steel for high-temp power/process piping only."},
    "A790": {"warn": ["B31.3"], "warnMsg": {"B31.3": "A790 Duplex -- NACE MR0175/ISO 15156 mandatory for sour service."}, "lock": ["B31.1", "B31.4", "B31.8", "B31.5", "B31.9", "B31.12", "AWWA", "NFPA13"], "lockMsg": "A790 Duplex not applicable for power, pipeline, utility, or hydrogen standards."},
    "API5L": {"warn": ["B31.3", "B31.12"], "warnMsg": {"B31.3": "API 5L under B31.3 -- pipeline/process interfaces only.", "B31.12": "API 5L under B31.12 -- hydrogen embrittlement evaluation required."}, "lock": ["B31.1", "B31.5", "B31.9", "EN13480", "SECIII", "RCCM", "AWWA", "NFPA13"], "lockMsg": "API 5L not applicable for power, refrigeration, building, nuclear, or fire/water standards."},
    "EN10216-2": {"lock": ["B31.1", "B31.3", "B31.4", "B31.8", "B31.12", "DNVF101", "ISO13623", "AWWA", "NFPA13", "SECIII"], "lockMsg": "EN 10216-2 applicable under EN 13480, EN 14161, or ISO 15649 only."},
    "EN10208-2": {"lock": ["B31.1", "B31.3", "B31.5", "B31.9", "B31.12", "EN13480", "SECIII", "RCCM", "AWWA", "NFPA13"], "lockMsg": "EN 10208-2 applicable under EN 14161 and ISO 13623 only."},
    "B619": {"lock": ["B31.4", "B31.8", "B31.9", "DNVF101", "ISO13623", "EN14161", "AWWA", "NFPA13"], "lockMsg": "Nickel alloy welded pipe (B619) not applicable for pipeline, offshore, fire, or water standards. B31.3 or EN 13480 for process service.", "warn": ["B31.12"], "warnMsg": {"B31.12": "Nickel alloys under B31.12 -- hydrogen embrittlement risk. Avoid unless specifically qualified. Verify per B31.12 Appendix."}},
    "B622": {"lock": ["B31.4", "B31.8", "B31.9", "DNVF101", "ISO13623", "EN14161", "AWWA", "NFPA13"], "lockMsg": "Nickel alloy seamless pipe (B622) not applicable for pipeline, offshore, fire, or water standards.", "warn": ["B31.12"], "warnMsg": {"B31.12": "Nickel alloys under B31.12 -- hydrogen embrittlement risk. Verify embrittlement resistance before specifying."}},
    "B280": {"lock": ["B31.1", "B31.3", "B31.4", "B31.8", "B31.12", "DNVF101", "ISO13623", "EN13480", "EN14161", "SECIII", "RCCM"], "lockMsg": "Copper ACR tube (B280) applicable under ASME B31.5 (refrigeration) only."},
    "B88": {"lock": ["B31.1", "B31.3", "B31.4", "B31.8", "B31.12", "DNVF101", "ISO13623", "EN13480", "EN14161", "SECIII", "RCCM"], "lockMsg": "Copper water tube (B88) applicable under ASME B31.9 (building services) or AWWA only."},
}

SS_SPECS = {"A312", "A358", "A376", "A790", "A928", "EN10216-5", "B619", "B622", "B161", "B165", "B167"}
CS_SPECS = {"A106", "A53", "A333", "A524", "A671", "A672", "A335"}
PIPELINE = {"API5L", "EN10208-2"}
EN_SPECS = {"EN10216-1", "EN10216-2", "EN10216-4", "EN10216-5", "EN10217-2"}
COPPER_SPECS = {"B280", "B88"}


def evaluate_pipe_rules(data: dict[str, Any]) -> dict[str, Any]:
    nps = (data.get("nps") or "").strip()
    sch = (data.get("sch") or "").strip()
    mat = (data.get("mat") or "").strip()
    spec = (data.get("spec") or "").strip()
    grade = (data.get("grade") or "").strip()
    mfg = (data.get("mfg") or "").strip()
    lentype = (data.get("lentype") or "").strip()
    dstd = (data.get("dstd") or "").strip()
    psl = (data.get("psl") or "").strip()
    svc = (data.get("svc") or "GEN").strip() or "GEN"
    coat = (data.get("coat") or "").strip()

    warnings: list[str] = []
    conflicts: list[str] = []

    # 1. Wall thickness & schedule validation (table selected by S-suffix per fixed file)
    is_s_sch = bool(re.match(r"^SCH \d+S$", sch))
    dim_tbl = DIM19 if is_s_sch else DIM
    wall_thickness = None
    if nps and sch:
        nps_entry = dim_tbl.get(nps)
        if nps_entry and sch in nps_entry["s"]:
            s_entry = nps_entry["s"][sch]
            wall_thickness = {
                "od": nps_entry["OD"],
                "wt": s_entry["wt"],
                "id": s_entry["id"],
                "std": "ASME B36.19M" if is_s_sch else "ASME B36.10M",
            }
        else:
            avail = list(nps_entry["s"].keys()) if nps_entry else []
            conflicts.append(
                f"NPS {nps} has no {sch} wall in {'ASME B36.19M' if is_s_sch else 'ASME B36.10M'}. "
                f"Defined: {', '.join(avail) if avail else 'none'}."
            )

    if is_s_sch and spec in CS_SPECS:
        warnings.append(
            "S-schedules (5S/10S/40S/80S) are ASME B36.19M for stainless/nickel alloys -- "
            "not applicable for CS/alloy-steel specs. Use B36.10M schedule (SCH 10/40/80, STD, XS)."
        )

    if not is_s_sch and nps in DIM and sch:
        s_map = DIM[nps]["s"]
        if sch in ("STD", "SCH 40") and "STD" in s_map and "SCH 40" in s_map and s_map["STD"]["wt"] != s_map["SCH 40"]["wt"]:
            warnings.append(
                f"NPS {nps}: STD ({s_map['STD']['wt']}) is NOT the same as SCH 40 ({s_map['SCH 40']['wt']}). "
                "STD = SCH 40 only up to NPS 10 -- confirm which the piping class calls for."
            )
        if sch in ("XS", "SCH 80") and "XS" in s_map and "SCH 80" in s_map and s_map["XS"]["wt"] != s_map["SCH 80"]["wt"]:
            warnings.append(
                f"NPS {nps}: XS ({s_map['XS']['wt']}) is NOT the same as SCH 80 ({s_map['SCH 80']['wt']}). "
                "XS = SCH 80 only up to NPS 8 -- confirm which the piping class calls for."
            )

    if sch and spec in EN_SPECS:
        warnings.append(
            f"EN {spec.replace('EN', '')} tube is ordered by OD x WT per EN 10220 -- "
            "the ASME schedule is only an equivalent wall; state WT in mm on the PO."
        )

    # 2. Typical length range
    len_tbl = LEN_RANGE.get(spec, LEN_RANGE["DEFAULT"])
    typical_length = len_tbl.get(lentype, "") if lentype else ""

    # 3. Heat treatment
    heat_treatment = get_ht_rule(spec, grade, psl, mfg)

    # 4. Dimension standard
    if spec in EN_SPECS:
        dimension_std = "EN10220"
    elif spec == "EN10208-2":
        dimension_std = "ISO4200"
    elif spec in CS_SPECS or spec in PIPELINE:
        dimension_std = "B36.10M"
    elif spec in SS_SPECS:
        dimension_std = "B36.19M"
    else:
        dimension_std = ""

    # 5. Joint efficiency (E / z)
    je_map = {
        "SMLS": "E = 1.0",
        "ERW": "E = 0.85",
        "SAW": "E = 0.80 to 1.0 (confirm per design std)",
        "EFW": "E = 0.85",
        "DRAWN": "E = 1.0",
    }
    welded = mfg in ("ERW", "SAW", "EFW")
    if dstd in ("B31.4", "B31.8") and welded:
        joint_efficiency = "E = 1.0 (pipeline code longitudinal joint factor)"
    elif dstd == "EN13480" and mfg and mfg not in ("SMLS", "DRAWN"):
        joint_efficiency = "z = 1.0 / 0.85 / 0.70 (by NDT extent)"
    elif dstd == "B31.3" and mfg == "SAW":
        joint_efficiency = "E = 0.95 (API 5L SAW, B31.3 Table A-1B)"
    else:
        joint_efficiency = je_map.get(mfg, "")

    # 6. Design standard & PSL compatibility
    ds_rule = DS_RULES.get(spec)
    if ds_rule and dstd:
        if dstd in ds_rule.get("lock", []):
            conflicts.append(ds_rule.get("lockMsg", f"{dstd} is not applicable for {spec}."))
        elif dstd in ds_rule.get("warn", []):
            msg = ds_rule.get("warnMsg", {}).get(dstd)
            if msg:
                warnings.append(msg)

    is_api = spec == "API5L" or mat == "API5L_MAT"
    if is_api and dstd == "DNVF101" and psl != "PSL2":
        conflicts.append("PSL 2 is MANDATORY for DNV-ST-F101 offshore/subsea. PSL 1 not acceptable.")

    # 7. Mandatory tests & Mill cert requirement
    svc_rule = TEST_RULES.get(svc, TEST_RULES["GEN"])

    if svc == "OFFSHORE" and (not coat or coat == "NONE"):
        warnings.append("External anti-corrosion coating is typically mandatory for offshore/subsea service (FBE, 3LPE, or 3LPP per ISO 21809).")

    return {
        "wall_thickness": wall_thickness,
        "typical_length": typical_length,
        "heat_treatment": heat_treatment,
        "dimension_std": dimension_std,
        "joint_efficiency": joint_efficiency,
        "mandatory_tests": svc_rule["mandatory"],
        "mill_cert": svc_rule["cert"],
        "mill_cert_label": svc_rule["certLabel"],
        "service_note": svc_rule["note"],
        "applicable_grades": GRADES.get(spec, []),
        "warnings": warnings,
        "conflicts": conflicts,
    }


class PipeRuleMiddleware(BaseHTTPMiddleware):
    """Evaluates Pipe Metallic engineering rules on incoming API requests and stores them on request.state.pipe_rules."""

    async def dispatch(self, request: Request, call_next):
        if not request.url.path.startswith("/api/"):
            return await call_next(request)

        payload: dict[str, Any] = dict(request.query_params)
        if request.method in ("POST", "PUT", "PATCH"):
            raw_body = await request.body()
            if raw_body:
                try:
                    parsed = json.loads(raw_body.decode("utf-8"))
                    if isinstance(parsed, dict):
                        payload.update(parsed)
                except ValueError:
                    pass

        request.state.pipe_rules = evaluate_pipe_rules(payload)
        response = await call_next(request)
        response.headers["X-Rules-Engine"] = "PipeRuleMiddleware-v5-fixed"
        return response