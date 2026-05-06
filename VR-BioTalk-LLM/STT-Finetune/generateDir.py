import csv

def process_line(line):
    command = line[0]
    filename = line[1]
    
    #make filename in the format of cmds_VRBT/fileName.txt
    filename = filename.split("/")
    filename = filename[-1]
    filename = filename.split(".mp3")
    filename = filename[0] + ".txt"
    filename = "cmds_VRBT_plots/" + filename

    with open(filename, "w") as file:
        file.write(command)



def main():
    input_file = 'dataset_STT_plots.csv'
    
    with open(input_file, mode='r', newline='', encoding='utf-8') as csvfile:
        csvreader = csv.reader(csvfile)
        header = next(csvreader)  # Skip the header row if there is one
        
        for row in csvreader:
            process_line(row)

if __name__ == "__main__":
    main()