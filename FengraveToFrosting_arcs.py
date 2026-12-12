import pandas as pd
import numpy as np
# define volume of frosting per inch traveled
FrostPerDist = 1
#how much z moves per mm traveled
total_frost = 100 #mm
#define the pendown dist
PenDownZ = -2

tot_dist = 0

# end ratio of end effector distance traveled to inputted distance
ScrewRatio = 8/32
prev_x = 0
prev_y = 0
prev_z = 0

cur_x = 0
cur_y = 0
cur_z = 0
froster_z = 0

# define data frame that will hold all of the schtuff
rows = []

df = pd.DataFrame(rows)

import re

# get's x y and z using radix or smth
def get_x(line):
    match = re.search(r"X([-+]?(?:\d+(?:\.\d*)?|\.\d+))", line)

    if match:
        return float(match.group(1))

    return None

def get_y(line):
    match = re.search(r"Y([-+]?(?:\d+(?:\.\d*)?|\.\d+))", line)

    if match:
        return float(match.group(1))

    return None

def get_z(line):
    match = re.search(r"Z([-+]?(?:\d+(?:\.\d*)?|\.\d+))", line)

    if match:
        return float(match.group(1))

    return None

def get_axis(line, axis):
    match = re.search(
        rf"{axis}([-+]?(?:\d+(?:\.\d*)?|\.\d+))",
        line,
    )

    if match:
        return float(match.group(1))

    return None

def set_z(line, z_value):
    z_word = f"Z{z_value:.4f}"
    if re.search(r"Z[-+]?(?:\d+(?:\.\d*)?|\.\d+)", line):
        return re.sub(
            r"Z[-+]?(?:\d+(?:\.\d*)?|\.\d+)",
            z_word,
            line,
            count=1,
        )

    return line.rstrip("\r\n") + f" {z_word}\n"


CurLine = 0
# updates cur_pos and prev_pos
def parseLine(line):
    global cur_x, cur_y, cur_z, froster_z, tot_dist, rows, prev_x, prev_y, prev_z

    # technically not needed, but makes life easier and this ain't c so who needs to optimize
    prev_x = cur_x
    prev_y = cur_y 
    prev_z = cur_z
    penDown = False # indicates of the pen is down

    command = re.search(r"(?:^|\s)G([0-3])(?:\s|$)", line)
    if command:
        g_code = int(command.group(1))

        if "X" in line:
            cur_x = get_x(line)
        if 'Y' in line:
            cur_y = get_y(line)
        if 'Z' in line:
            cur_z = get_z(line)

        #check if the pen is down
        if cur_z == PenDownZ:
            penDown = True

        if g_code in (0, 1):
            move_dist = np.sqrt(
                (cur_x-prev_x)**2 + (cur_y-prev_y)**2
            )
        else:
            # I and J specify the arc center relative to the start position.
            center_x = prev_x + (get_axis(line, "I") or 0)
            center_y = prev_y + (get_axis(line, "J") or 0)
            start_angle = np.arctan2(prev_y-center_y, prev_x-center_x)
            end_angle = np.arctan2(cur_y-center_y, cur_x-center_x)
            angle = end_angle - start_angle

            if g_code == 2:  # clockwise
                if angle >= 0:
                    angle -= 2 * np.pi
            else:  # counterclockwise
                if angle <= 0:
                    angle += 2 * np.pi

            radius = np.hypot(prev_x-center_x, prev_y-center_y)
            arc_dist = radius * abs(angle)
            move_dist = np.hypot(arc_dist, cur_z-prev_z)

        tot_dist += move_dist
        if penDown:
            froster_z += move_dist * FrostPerDist * ScrewRatio

        updated_command = set_z(line, froster_z)
        rows.append({
            "gcode": line.rstrip("\r\n"),
            "x": cur_x,
            "y": cur_y,
            "z": cur_z,
            "distance_moved": move_dist,
            "pen_down": penDown,
            "z_command": froster_z,
            "updated_gcode": updated_command.rstrip("\r\n"),
        })
        return updated_command
    return False
    
filename = input("Enter the name of the gcode file: ")

with open(filename, "r") as originalFile, open(
    "frosting_" + filename, "w"
) as newFile:
    for line_num, line in enumerate(originalFile):
        CurLine = line_num
        updated_command = parseLine(line)
        if updated_command is False:
            updated_command = line
        newFile.write(updated_command.rstrip("\r\n") + "\n")

df = pd.DataFrame(rows)
df.to_csv("debug_" + filename, index=False)
# see if we have enough frosting

print(f"Total distance traveled: {tot_dist:.4f} inches")
print(f"Total frosting used: {tot_dist * FrostPerDist:.4f} inches")
if tot_dist * FrostPerDist > total_frost:
    FrostPerDist = total_frost / tot_dist # just use less I guess lol