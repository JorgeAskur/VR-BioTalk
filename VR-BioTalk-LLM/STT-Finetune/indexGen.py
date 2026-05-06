import csv
import os

def getCommand(fileName):
    file = open(fileName, "r")
    ret = file.read()
    file.close()
    return ret

if __name__ == "__main__":
    path = "cmds_VRBT_plots"

    with open("dataset_STT_plots.csv", "w", newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Command", "Filename"])
        for x in os.listdir(path):
            if x.endswith(".txt"):
                command = getCommand(path + "//" + x)
                command = command.replace("\n", "")
                for index in range(0, 13):
                    writer.writerow([command, 'audioData/'+ x.strip(".txt") + "_" + str(index) +'.mp3'])