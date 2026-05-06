from ollama import ChatResponse, chat, Options
from sympy import re
import torch
from transformers import AutomaticSpeechRecognitionPipeline, WhisperForConditionalGeneration, WhisperTokenizer, WhisperProcessor
from peft import PeftConfig, PeftModel
import os
import socket 
import select
import time
import math
import logging
from huggingface_hub import login
import time
import signal, threading, socket, select, time

shutdown = threading.Event()        # 1 global flag

def _handle_sigint(signum, frame):  # 2 simple handler
    print("\nCTRL-C received – shutting down …")
    shutdown.set()

signal.signal(signal.SIGINT, _handle_sigint)

# Log in to Hugging Face Hub with your token
login(token="")

class Plot:
  id = ""
  date = ""
  phenotype = ""
  number_of_plants = 0
  height = 0
  width = 0
  length = 0
  convex_hull = 0
  projected_area = 0
  number_of_leaves = 0
  leaf_area = 0
  leaf_area_index = 0
  stem_diameter = 0
  stem_height = 0

  plant_ids = []
  def print(self):
    print("ID: ", self.id)
    print("Date: ", self.date)
    print("Phenotype: ", self.phenotype)
    print("Number of plants: ", self.number_of_plants)
    print("Height: ", self.height)
    print("Width: ", self.width)
    print("Length: ", self.length)
    print("Convex hull: ", self.convex_hull)
    print("Number of leaves: ", self.number_of_leaves)
    print("Projected area: ", self.projected_area)
    print("Leaf area: ", self.leaf_area)
    print("Leaf area index: ", self.leaf_area_index)
    print("Plant IDs: ", self.plant_ids)
  
plot_list = {}
groups = {1: [], 2: [], 3: [], 4: [], 5: []}
selected_plots = []
client_socket = None

numeric_traits = ["number_of_plants", "height", "width", "length", "convex_hull", "projected_area", "leaf_area", "leaf_area_index", "stem_diameter", "stem_height", "number_of_leaves"]

############################################
# Plot functions
############################################

def sort_plots(trait, order):
  global selected_plots, groups, plot_list
  sorted_plots = []
  revert = False
  plots_to_sort = plot_list.values()
  trait = trait.lower()

  if order == "asc":
    revert = False
  else:
    revert = True

  if trait == "number_of_plants":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.number_of_plants, reverse=revert)
  elif trait == "height":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.height, reverse=revert)
  elif trait == "width":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.width, reverse=revert)
  elif trait == "length":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.length, reverse=revert)
  elif trait == "convex_hull":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.convex_hull, reverse=revert)
  elif trait == "projected_area":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.projected_area, reverse=revert)
  elif trait == "leaf_area":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.leaf_area, reverse=revert)
  elif trait == "leaf_area_index":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.leaf_area_index, reverse=revert)
  elif trait == "stem_diameter":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.stem_diameter, reverse=revert)
  elif trait == "stem_height":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.stem_height, reverse=revert)
  elif trait == "number_of_leaves":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.number_of_leaves, reverse=revert)
  else:
    return []
  return sorted_plots

def sort_list_plots(plots, trait, order):
  sorted_plots = []
  revert = False
  plots_to_sort = plots
  trait = trait.lower()

  if order == "asc":
    revert = False
  else:
    revert = True

  if trait == "number_of_plants":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.number_of_plants, reverse=revert)
  elif trait == "height":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.height, reverse=revert)
  elif trait == "width":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.width, reverse=revert)
  elif trait == "length":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.length, reverse=revert)
  elif trait == "convex_hull":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.convex_hull, reverse=revert)
  elif trait == "projected_area":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.projected_area, reverse=revert)
  elif trait == "leaf_area":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.leaf_area, reverse=revert)
  elif trait == "leaf_area_index":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.leaf_area_index, reverse=revert)
  elif trait == "stem_diameter":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.stem_diameter, reverse=revert)
  elif trait == "stem_height":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.stem_height, reverse=revert)
  elif trait == "number_of_leaves":
    sorted_plots = sorted(plots_to_sort, key=lambda x: x.number_of_leaves, reverse=revert)
  else:
    return []
  return sorted_plots
def get_trait(plot, trait):
  if trait == "id":
    return plot.id
  elif trait == "date":
    return plot.date
  elif trait == "number_of_plants":
    return plot.number_of_plants
  elif trait == "phenotype":
    return plot.phenotype
  elif trait == "height":
    return plot.height
  elif trait == "width":
    return plot.width
  elif trait == "length":
    return plot.length
  elif trait == "convex_hull":
    return plot.convex_hull
  elif trait == "projected_area":
    return plot.projected_area
  elif trait == "leaf_area":
    return plot.leaf_area
  elif trait == "leaf_area_index":
    return plot.leaf_area_index
  elif trait == "plant_ids":
    return plot.plant_ids
  elif trait == "stem_diameter":
    return plot.stem_diameter
  elif trait == "stem_height":
    return plot.stem_height
  elif trait == "number_of_leaves":
    return plot.number_of_leaves
  else:
    return None

############################################
# Tool functions
############################################

def get_plot_trait(plot_id, trait):
  """
  Get the trait of the selected plots or an specified one, only one trait at a time.

  Args: 
    plot_id (string): id of the plot to be queried. Possible values are "selected", "all" or an individual integer (as a string).
    trait (string): Trait to be queried, e.g. "id". Possible values are "id", "date", "number_of_plants", "phenotype", "height", "width", "length", 
    "convex_hull", "number_of_leaves", "projected_area", "leaf_area", "leaf_area_index", "stem_diameter", "stem_height", "plant_ids", and "all".

  Returns: 
    None: Sends the trait to the client
  """
  try:
    global plot_list, selected_plots, groups
    if (plot_id is None or trait is None):
      send_to_client([], "I do not understand", [])
      return
    if plot_id == "selected":
      if selected_plots == []:
        send_to_client([], "No plots selected", [])
        return
      data_to_send = []
      for plot in selected_plots:
        if trait == "all":
          data_to_send.append([plot.id, plot.date, plot.number_of_plants, plot.phenotype, plot.height, plot.width, plot.length, plot.convex_hull, plot.projected_area, plot.number_of_leaves, plot.leaf_area, plot.leaf_area_index, plot.stem_diameter, plot.stem_height, plot.plant_ids])
        else:
          data_to_send.append(get_trait(plot, trait))
          if data_to_send[-1] is None:
            send_to_client([], "Trait not recognized", [])
            return
      send_to_client(selected_plots, "show_info", data_to_send, trait)
    elif plot_id == "all":
      data_to_send = []
      for plot in list(plot_list.values()):
        if trait == "all":
          data_to_send.append([plot.id, plot.date, plot.number_of_plants, plot.phenotype, plot.height, plot.width, plot.length, plot.convex_hull, plot.projected_area, plot.number_of_leaves, plot.leaf_area, plot.leaf_area_index, plot.stem_diameter, plot.stem_height, plot.plant_ids])
        else:
          data_to_send.append(get_trait(plot, trait))
          if data_to_send[-1] is None:
            send_to_client([], "Trait not recognized", [])
            return
      send_to_client(list(plot_list.values()), "show_info", data_to_send, trait)
    else:
      plot_id = int(plot_id.replace(",", ""))
      if plot_id not in plot_list.keys():
        send_to_client([], "Plot id not found", [])
        return
      plot = plot_list[int(plot_id)]
      data_to_send = []
      if trait == "all":
          data_to_send.append([plot.id, plot.date, plot.number_of_plants, plot.phenotype, plot.height, plot.width, plot.length, plot.convex_hull, plot.number_of_leaves, plot.projected_area, plot.leaf_area, plot.leaf_area_index, plot.stem_diameter, plot.stem_height, plot.plant_ids])
      else:
        data_to_send.append(get_trait(plot, trait))
        if data_to_send[-1] is None:
          send_to_client([], "Trait not recognized", [])
          return
      send_to_client([plot], "show_info", data_to_send, trait)
  except Exception as e:
    print("Error: ", e)
    return
  
def get_n_plots(n, trait, order):
  """
  Get the top or bottom n plots based on a trait and add them to the selected group.
  
  Args:
    n (int): Number of plots to select
    trait (string): Trait to sort the plots by, e.g. "height". Possible values are "number_of_plants", "height", "width", "length", "convex_hull", "number_of_leaves", "projected_area", "leaf_area", "leaf_area_index".
    order (string): Order to sort the plots by, e.g. "desc" for top and "asc" for bottom. Possible values are "asc" or "desc".
  
  Returns:
    None: Adds the resulting plots to the selected group
  """
  try:
    global selected_plots, plot_list, groups
    if trait not in numeric_traits:
      send_to_client ([], "Trait not recognized", [])
      return
    if (n is None or trait is None or order is None):
      send_to_client([], "I do not understand", [])
      return
    n = int(n)
    sorted_plots = sort_plots(trait, order)
    if n > len(sorted_plots):
      selected_plots = sorted_plots
      send_to_client(sorted_plots, "top_n_plots", [trait, len(sorted_plots)])
    elif sorted_plots == []:
      selected_plots = []
      send_to_client([], "No plots to return", [])
    else:
      print("Number of plots: ", len(sorted_plots))
      send_to_client(sorted_plots[:n], "top_n_plots", [trait, n])
      selected_plots = sorted_plots[:n]
  except Exception as e:
    print("Error: ", e)

def move_to_group(group):
  """
    Move the selected plots to a specified group.
    Args:
      group (str): Group where plots should be moved. Can be "selected" or an integer (as a string) from "1" to "5".
    
    Returns:
      None: Adds the plots to the given group.
  """
  try:
    global selected_plots, groups
    plots = selected_plots
    if (not group):
      send_to_client([], "I do not understand", [])
      return
    if str(group) == "selected":
      send_to_client(selected_plots, "groups", group="selected")
    elif int(group) == 1:
      groups[1] = plots
      send_to_client(groups[1], "groups", [], group="1")
    elif int(group) == 2:
      groups[2] = plots
      send_to_client(groups[2], "groups", [], group="2")
    elif int(group) == 3:
      groups[3] = plots
      send_to_client(groups[3], "groups", [], group="3")
    elif int(group) == 4:
      groups[4] = plots
      send_to_client(groups[4], "groups", [], group="4")
    elif int(group) == 5:
      groups[5] = plots
      send_to_client(groups[5], "groups", [], group="5")
    else:
      send_to_client([], "Group not recognized", [])
    return
  except Exception as e:
    print("Error: ", e)

def clear_group(group):
  """
  Clear the plots in the specified group.

  Args:
    group (str): Group to be cleared. Can be "selected", "all" or an integer (as a string) from "1" to "5".

  Returns:
    None: Clears the plots in the given group.
  """
  try:
    global selected_plots, groups
    if (group is None):
      send_to_client([], "I do not understand", [])
      return
    if group == "selected":
      selected_plots.clear()
      groups[0].clear()
      send_to_client([], "groups", [0])
    elif group == "all":
      for key in groups.keys():
        groups[key].clear()
      selected_plots.clear()
      send_to_client([], "groups", [], group="all")
    elif int(group) == 1:
      groups[1].clear()
      send_to_client(groups[1], "groups", [], group="1")
    elif int(group) == 2:
      groups[2].clear()
      send_to_client(groups[2], "groups", [], group="2")
    elif int(group) == 3:
      groups[3].clear()
      send_to_client(groups[3], "groups", [], group="3")
    elif int(group) == 4:
      groups[4].clear()
      send_to_client(groups[4], "groups", [], group="4")
    elif int(group) == 5:
      groups[5].clear()
      send_to_client(groups[5], "groups", [], group="5")
    else:
      send_to_client([], "Group not recognized", [])
    return
  except Exception as e:
    print("Error: ", e)

def get_plots_with_condition(condition, value, trait):
  """
  Get plots that satisfy a specific condition based on a trait.

  Args:
    condition (str): Condition to be checked. Possible values are ">" which is greater than, "<" which is less than, ">=" which is greater than or equal to, "<=" which is less than or equal to, "==" which is equal to, and "!=" which is not equal to.
    value (float): Value to be compared against.
    trait (str): Trait to be checked, e.g. "height". Possible values are "number_of_plants", "height", "width", "length", "convex_hull", "number_of_leaves", "projected_area", "leaf_area", "leaf_area_index", "stem_diameter", "stem_height".

  Returns:
    None: Adds the plots that satisfy the condition to the selected group.
  """
  try:
    global selected_plots, plot_list, groups
    if trait not in numeric_traits:
      send_to_client([], "Trait not recognized", [])
      return
    if (condition is None or trait is None or value is None):
      send_to_client([], "I do not understand", [])
      return
    value = float(value)
    sorted_plots = sort_plots(trait, "asc")
    condition = str(condition)
    selected_plots = []
    EPS = 1e-9

    if condition == ">":
      #look for the first plot that satisfies the condition
      for plot in sorted_plots:
        if get_trait(plot, trait) > value:
          selected_plots.append(plot)
    elif condition == "<":
      #look for the first plot that satisfies the condition
      for plot in sorted_plots:
        if get_trait(plot, trait) < value:
          selected_plots.append(plot)
    elif condition == ">=":
      #look for the first plot that satisfies the condition
      for plot in sorted_plots:
        if get_trait(plot, trait) >= value:
          selected_plots.append(plot)
    elif condition == "<=":
      #look for the first plot that satisfies the condition
      for plot in sorted_plots:
        if get_trait(plot, trait) <= value:
          selected_plots.append(plot)
    elif condition == "==":
        selected_plots = [p for p in plot_list.values() if abs(get_trait(p, trait) - value) < EPS]
    elif condition == "!=":
        selected_plots = [p for p in plot_list.values() if abs(get_trait(p, trait) - value) >= EPS]
    else:
      send_to_client([], "Condition not recognized", [])
      return
    if len(selected_plots) > 0:
        send_to_client(selected_plots, "condition", [trait, condition, value])
    else:
      send_to_client([], "No plots satisfy the condition", [])
  except Exception as e:
    print("Error: ", e)

def show_distribution(group, trait):
  """
  Show the distribution of a trait for the selected plots or a specified group.

  Args:
    group (str): Group to be queried. Possible values are "selected", "all" or an integer (as a string) from "1" to "5".
    trait (str): Trait to be queried, e.g. "height". Possible values are "number_of_plants", "height", "width", "length", "convex_hull", "number_of_leaves", "projected_area", "leaf_area", "leaf_area_index", "stem_diameter", "stem_height".

  Returns:
    None: Sends the distribution to the client.
  """
  try:
    global selected_plots, plot_list, groups

    if trait not in numeric_traits:
      send_to_client([], "Trait not recognized", [])
      return
    
    if (not group or trait is None):
      send_to_client([], "I do not understand", [])
      return
    if str(group) == "selected":
      plots = selected_plots
    elif str(group) == "all":
      plots = list(plot_list.values())
    elif int(group) == 1:
      plots = groups[1]
    elif int(group) == 2:
      plots = groups[2]
    elif int(group) == 3:
      plots = groups[3]
    elif int(group) == 4:
      plots = groups[4]
    elif int(group) == 5:
      plots = groups[5]
    else:
      send_to_client([], "Group not recognized", [])
      return

    if plots == []:
      send_to_client([], "No plots in the specified group", [])
      return
    
    data_to_send = []
    #print("Number of plots: ", len(plots))
    p = sort_list_plots(plots, trait, "asc")
    #print("Number of plots after sorting: ", len(plots))
    for plot in p:
      if get_trait(plot, trait) is None:
        send_to_client([], "Trait not recognized", [])
        return
      else:
        print("Plot ID: ", plot.id, "Trait: ", get_trait(plot, trait))
        data_to_send.append(get_trait(plot, trait))
    send_to_client(p, "dist", data_to_send, trait, group=group)
  except Exception as e:
    print("Error: ", e)

def show_plots(group):
  """
  Only show the plots in the selected group or a specified one.
  Args:
    group (str): Group to be queried. Possible values are "selected", "all" or an integer (as a string) from "1" to "5".
  
  Returns:
    None: Sends the plots to the client.
  """
  try:
    global selected_plots, plot_list, groups
    if (group is None):
      send_to_client([], "Group not recognized", [])
      return
    if str(group) == "selected":
      plots = selected_plots
    elif str(group) == "all":
      plots = list(plot_list.values())
    elif int(group) == 1:
      plots = groups[1]
    elif int(group) == 2:
      plots = groups[2]
    elif int(group) == 3:
      plots = groups[3]
    elif int(group) == 4:
      plots = groups[4]
    elif int(group) == 5:
      plots = groups[5]
    else:
      send_to_client([], "Group not recognized", [])
      return
    if plots == []:
      send_to_client([], "No plots in the selected group", [])
      return
    send_to_client(plots, "only_show", [], group=group)
    return
  except Exception as e:
    print("Error: ", e)
    return
  
def get_percentile_plots(percentile, trait, order="asc"):
  """
  Get the plots that are in the top or lower n-th percentile based on a trait.

  Args:
    percentile (int): n-th Percentile to be calculated. Possible values are from 0 to 100.
    trait (str): Trait to be queried, e.g. "height". Possible values are "number_of_plants", "height", "width", "length", "convex_hull", "number_of_leaves", "projected_area", "leaf_area", "leaf_area_index", "stem_diameter", "stem_height".
    order (str): Order to sort the plots by, e.g. "asc". Possible values are "asc" or "desc".

  Returns:
    None: Adds the plots in the percentile to the selected group.
  """
  try:
    if trait not in numeric_traits:
      send_to_client([], "Trait not recognized", [])
      return
    elif order not in ["asc", "desc"]:
      send_to_client([], "Order not recognized", [])
      return
    elif (not percentile):
      send_to_client([], "Percentile not recognized", [])
      return
    elif (not trait):
      send_to_client([], "Trait not recognized", [])
      return
    
    s = str(percentile)
    s = re.sub(r'\s*(st|nd|rd|th)\s*$', '', s.strip(), flags=re.I)
    percentile = int(s)

    if percentile >= 100 or percentile < 0:
      send_to_client([], "Percentile not recognized", [])
      return
    global selected_plots, plot_list
    sorted_plots = sort_plots(trait, order)
    if sorted_plots == []:
      send_to_client([], "No plots to return", [])
      return
    n = max(1 if percentile > 0 else 0, math.ceil(len(sorted_plots) * (percentile / 100)))
    selected_plots = sorted_plots[:n]
    send_to_client(selected_plots, "percentile", [percentile, trait])
    return
  except Exception as e:
    print("Error: ", e)
    return

def clarification(question):
  """
  Clarify the question asked by the user.

  Args:
    question (str): Ask what you want to clarify to the user.

  Returns:
    None: Sends the clarification to the client.
  """
  try:
    send_to_client([], "clarify", [question])
    return
  except Exception as e:
    print("Error: ", e)
    return

def compare_groups(group1, group2, trait):
  """
  Compare the groups based on a trait.

  Args:
    group1 (str): Group to be compared. Possible values are "selected" or an integer (as a string) from "1" to "5".
    group2 (str): Group to be compared. Possible values are "selected" or an integer (as a string) from "1" to "5".
    trait (str): Trait to be compared, e.g. "height". Possible values are "number_of_plants", "height", "width", "length", "convex_hull", "number_of_leaves", "projected_area", "leaf_area", "leaf_area_index", "stem_diameter", "stem_height".

  Returns:
    None: Sends the comparison to the client.
  """
  try:
    global plot_list, groups, selected_plots
    if (not group1 or not group2 or not trait):
      send_to_client([], "Arguments not recognized", [])
      return
    if str(group1) == "selected":
      plots1 = selected_plots
    elif int(group1) == 1:
      plots1 = groups[1]
    elif int(group1) == 2:
      plots1 = groups[2]
    elif int(group1) == 3:
      plots1 = groups[3]
    elif int(group1) == 4:
      plots1 = groups[4]
    elif int(group1) == 5:
      plots1 = groups[5]
    else:
      send_to_client([], "Group not recognized", [])
      return
    if group2 == "selected":
      plots2 = selected_plots
    elif int(group2) == 1:
      plots2 = groups[1]
    elif int(group2) == 2:
      plots2 = groups[2]
    elif int(group2) == 3:
      plots2 = groups[3]
    elif int(group2) == 4:
      plots2 = groups[4]
    elif int(group2) == 5:
      plots2 = groups[5]
    else:
      send_to_client([], "Group not recognized", [])
      return
    if plots1 == []:
      send_to_client([], "No plots in the first group", [])
      return
    if plots2 == []:
      send_to_client([], "No plots in the second group", [])
      return
    
    if trait not in numeric_traits:
      send_to_client([], "Trait not recognized", [])
    else:
      trait = trait.lower()
      plots1 = sort_list_plots(plots1, trait, "asc")
      plots2 = sort_list_plots(plots2, trait, "asc")
      print("Plots 1: ", len(plots1), "Plots 2: ", len(plots2))
      send_to_client([plots1, plots2], "compare", [trait, group1, group2])
  except Exception as e:
    print("Error: ", e)
  
############################################
# STT functions
############################################

def setup_STT():
  device = "cuda:0" if torch.cuda.is_available() else "cpu"
  torch_dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float16

  peft_model_id = "JorgeAskur/openai-whisper-large-v3-turbo-vrbt_plots" #large-v3"
  language = "English"
  task = "transcribe"

  # Load the PEFT configuration and base model
  peft_config = PeftConfig.from_pretrained(peft_model_id)
  model = WhisperForConditionalGeneration.from_pretrained(
      peft_config.base_model_name_or_path, device_map=device
  )
  model = PeftModel.from_pretrained(model, peft_model_id)

  # Load tokenizer and processor for the Whisper model
  tokenizer = WhisperTokenizer.from_pretrained(
      peft_config.base_model_name_or_path, language=language, task=task
  )
  processor = WhisperProcessor.from_pretrained(
      peft_config.base_model_name_or_path, language=language, task=task
  )
  feature_extractor = processor.feature_extractor

  # Create the ASR pipeline with the model, tokenizer, and feature extractor
  pipe = AutomaticSpeechRecognitionPipeline(
      model=model, tokenizer=tokenizer, feature_extractor=feature_extractor
  )
  return pipe

############################################
# LLM
############################################

def get_LLM_response(question):
  available_functions = {
    'get_plot_trait': get_plot_trait,
    'get_n_plots': get_n_plots,
    'move_to_group': move_to_group,
    'clear_group': clear_group,
    'get_plots_with_condition': get_plots_with_condition,
    'show_distribution': show_distribution,
    'show_plots': show_plots,
    'get_percentile_plots': get_percentile_plots,
    'clarification': clarification,
    'compare_groups': compare_groups
  }
  prompt = '''
  You are an AI assistant that allows the user to execute commands in a interactive field simulation. You can call the given tools to execute the user's intentions.
  Never make up functionality that is not in the tools. If the tool does not exist, you should not execute it. If an argument does not exist, you should not make up a value for it.
  Never use an incorrect data type for an argument. If the argument is a string, you should not use an integer. If the argument is an integer, you should not use a string, unless the tool specifically asks for a string.
  You are encouraged to use multiple tool calls to achieve the user's intention. You can also ask for clarification if the user's intention is not clear.

  Example 1:

  User's query : Give me all the plots taller than 5 cm, put them in group 2 and give me the top 3 plots based on height.

  Expected tool calls:
  1. get_plots_with_condition
    Arguments: condition='>', value=5, trait='height'
  2. move_to_group
    Arguments: group=2
  3. get_n_plots
    Arguments: n=3, trait='height', order='asc'

  Example 2:

  User's query: I want to see the top 5 plots based on leaf area, sorted in descending order, and move them to group 3.

  Expected tool calls:
  1. get_n_plots
    Arguments: n=5, trait='leaf_area', order='desc'
  2. move_to_group
    Arguments: group=3

  If you recieve a query that says ignore it, you should not execute any tool calls, do not ask for clarification in this specific case.
  User's query: {question}
  '''

  messages = [{'role': 'user', 'content': prompt.format(question=question)}]
  print('Prompt:', question)
  
  start_time_LLM = time.time()
  response: ChatResponse = chat(
    'qwen3:8b',
    messages=messages,
    tools=[get_plot_trait, get_n_plots, move_to_group, clear_group, get_plots_with_condition, show_distribution, 
              show_plots, get_percentile_plots, clarification, compare_groups],
    options=Options(
      num_ctx=65535,
    ),
  )
  end_time_LLM = time.time()
  
  print("LLM Inference Time: ", (end_time_LLM - start_time_LLM))

  if response.message.tool_calls:
    # There may be multiple tool calls in the response
    print(response.message.tool_calls)
    for tool in response.message.tool_calls:
      # Ensure the function is available, and then call it
      if function_to_call := available_functions.get(tool.function.name):
        print('Calling function:', tool.function.name)
        print('Arguments:', tool.function.arguments)
        try :
          # Call the function with the provided arguments
          if isinstance(tool.function.arguments, dict):
            output = function_to_call(**tool.function.arguments)
          else:
            print('Arguments should be a dictionary')
            return 'Arguments should be a dictionary'
        except Exception as e:
          print('Error occurred while calling function:', e)
      else:
        print('Function', tool.function.name, 'not found')
        return 'Function not found'
  else:
    print('No tool calls returned from model')
    return 'No tool calls returned from model'
  print('\n')
  return response.message.tool_calls

############################################
# Data reading functions
############################################

def read_plot_files(results_path):
  plots = {}
  plot_count = 0
  for path in os.listdir(results_path):
    file_path = os.path.join(results_path, path)
    plot = Plot()

    with open(file_path, 'r') as file:
      for line in file:
        line = line.strip("\n")
        if "Plant IDs" in line:
          plot.plant_ids = line.split(":")[1].replace(" ", "").replace("[", "").replace("]","").replace("'","").split(",")
        elif "ID" in line:
          plot.id = line.split(":")[1].replace(" ", "")
        elif "Date" in line:
          plot.date = line.split(":")[1].replace(" ", "")
        elif "Number of plants" in line:
          plot.number_of_plants = int(line.split(":")[1].replace(" ", ""))
        elif "Number of leaves" in line:
          plot.number_of_leaves = int(line.split(":")[1].replace(" ", ""))
        elif "Phenotype" in line:
          plot.phenotype = line.split(":")[1].replace(" ", "")
        elif "Height" in line:
          plot.height = float(line.split(":")[1].replace(" ", ""))
        elif "Width" in line:
          plot.width = float(line.split(":")[1].replace(" ", ""))
        elif "Length" in line:
          plot.length = float(line.split(":")[1].replace(" ", ""))
        elif "Convex hull" in line:
          plot.convex_hull = float(line.split(":")[1].replace(" ", ""))
        elif "Projected area" in line:
          plot.projected_area = float(line.split(":")[1].replace(" ", ""))
        elif "Total leaf area" in line:
          plot.leaf_area = float(line.split(":")[1].replace(" ", ""))
        elif "Leaf area index" in line:
          plot.leaf_area_index = float(line.split(":")[1].replace(" ", ""))
        elif "Stem diameter" in line:
          plot.stem_diameter = float(line.split(":")[1].replace(" ", ""))
        elif "Stem height" in line:
          plot.stem_height = float(line.split(":")[1].replace(" ", ""))
    plots[int(plot.id)] = plot
    plot_count += 1
  print ("Plots read: ", plot_count)
  return plots

############################################
# Client communication functions
############################################

def send_to_client(plots, type, data, trait=None, group=None):
  global client_socket, selected_plots, groups
  try:
    to_send = ""
    if type == "show_info":
      to_send += "SHOW_MARKER"
      if trait == "all":
        for plot in plots:
          to_send += str(plot.id) + ","
          for k, v in plot.__dict__.items():
            if k not in ("plant_ids", "date", "phenotype"):  # keep as you prefer
              to_send += f"{k},{v};"
      else:
        for plot, value in zip(plots, data):
          to_send += f"{plot.id},{trait},{value};"
    elif type == "dist":
      to_send += "DIST_MARKER"
      for i, plot in enumerate(plots):
        if trait == "all":
          for t, v in plot.__dict__.items():
            if t not in ("id", "plant_ids", "date", "phenotype"):
              to_send += f"{plot.id},{t},{v};"
        else:
          to_send += f"{plot.id},{trait},{data[i]};"
      to_send += f"--Group--{group};"
    elif type == "groups":
      to_send += "GROUPS_MARKER"
      if group == "all":
        for group in groups.keys():
          to_send += "Group " + str(group) + ":"
          for plot in groups[group]:
            to_send += str(plot.id) + ","
          to_send += ";"
      elif group == "selected":
        to_send += "Group selected:"
        for plot in selected_plots:
          to_send += str(plot.id) + ","
        to_send += ";"
      else:
        to_send += "Group " + str(group) + ":"
        for plot in groups[int(group)]:
          to_send += str(plot.id) + ","
        to_send += ";"
    elif type == "only_show":
      to_send += "ONLY_SHOW_MARKER"
      for plot in plots:
        to_send += str(plot.id) + ","
      to_send += ";"
      to_send += "--Group--" + str(group) + ";"
    elif type == "percentile":
      to_send += "PERCENTILE_MARKER"
      for plot in plots:
        to_send += str(plot.id) + ","
      to_send += ";"
    elif type == "condition":
      to_send += "CONDITION_MARKER"
      for plot in plots:
        to_send += str(plot.id) + ","
      to_send += ";"
    elif type == "top_n_plots":
      to_send += "TOP_N_MARKER"
      for plot in plots:
        to_send += str(plot.id) + ","
      to_send += ";"
    elif type == "error":
      to_send += "ERROR_MARKER"
      return
    elif type == "clarify":
      to_send += "CLARIFY_MARKER"
      to_send += data[0]
    elif type == "compare":
      to_send += "COMPARE_MARKER"
      i = 0
      for group in plots:
        to_send += "Group " + data[i + 1] + ":"
        for plot in group:
          to_send += str(plot.id) + "-" + str(plot.__dict__[data[0]]) + ","
        to_send += ";"
        i += 1
      to_send += data[0]
    else:
      to_send += "ERROR_MARKER"
      to_send += type
    
    to_send += "FUNC_END_MARKER"
    print("Sending to client: ", to_send)
    client_socket.sendall(to_send.encode())
    
  except BrokenPipeError:
    print("Client closed the connection abruptly")
    return
  except Exception as e:
    print("Error sending data to client: ", e)
    return

def init_server(stt_pipe, ip, port):
    global client_socket
    os.makedirs("log", exist_ok=True)
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    host = ip
    port = port
    server_socket.bind((host, port))
    server_socket.listen(5)
    server_socket.settimeout(1.0)   
    print(f"Listening for connections on {host}:{port}")
    try:
        while not shutdown.is_set():  # This loop ensures that the server continues to listen for new connections
            try:
                client_socket, client_address = server_socket.accept()
                print (f"Accepted connection from {client_address}")
                client_socket.settimeout(1.0)
                process_client_connection(stt_pipe, saved_audio_filename="received.wav")
            except socket.timeout:
                continue 
            except Exception as client_e:
                print(f"Error occurred with client {client_address}: {client_e}")
    except Exception as e:
        print(f"Error occurred in server: {e}")
    finally:
        print("Shutting down server")
        server_socket.close()  # Ensure server socket is closed properly

def process_client_connection(
    stt_pipe,
    saved_audio_filename: str = "received.wav"
):
    """
    Handles one client connection (global `client_socket`).

    *   Receives a WAV file delimited by b"EOF_MARKER".
    *   Runs Whisper STT.
    *   Sends back **two frames**:
        1.  "STT: <transcript>" + CMD_END_MARKER
        2.  Tool-call output (assembled in send_to_client)   + CMD_END_MARKER
    """

    global client_socket
    delimiter = b"EOF_MARKER"
    frame_end = b"CMD_END_MARKER"
    timeout   = 18000     # seconds for select()

    while True:
      ready, _, _ = select.select([client_socket], [], [], timeout)
      if not ready:
          print("Client inactive – closing.")
          break
      if shutdown.is_set():
          print("Shutdown signal received – closing client connection.")
          break
      # ─────────────── 1) Receive exactly one WAV file ────────────────
      buf = b""
      with open(saved_audio_filename, "wb") as wav_file:
          while True:
              if shutdown.is_set():
                print("Shutdown signal received – closing client connection.")
                break
              chunk = client_socket.recv(4096)
              if not chunk:      # peer closed
                  print("Socket closed while receiving audio.")
                  return

              buf += chunk
              idx = buf.find(delimiter)
              if idx != -1:
                  wav_file.write(buf[:idx])   # all bytes before tag
                  break                       # done with this upload

              # optional: flush everything except a tiny tail to bound RAM
              if len(buf) > len(delimiter):
                  keep = buf[-(len(delimiter) - 1):]
                  wav_file.write(buf[:-(len(delimiter) - 1)])
                  buf = keep

      # ─────────────── 2) Speech-to-text ──────────────────────────────
      print("STT → Whisper")
      t0 = time.time()
      transcript = stt_pipe(saved_audio_filename)["text"]
      t1 = time.time()
      print(f"STT time: {t1 - t0:.2f}s")
      logging.info(f"stt:{transcript}")

      # ── send STT frame (own CMD_END_MARKER) ─────────────────────────
      try:
          client_socket.sendall(("STT: " + transcript).encode("utf-8"))
          client_socket.sendall(frame_end)            # <── here
      except BrokenPipeError:
          print("Client disconnected after STT.")
          return

      # ─────────────── 3) LLM tool-calling ───────────────────────────
      print("LLM → reasoning / tool calls")
      t0 = time.time()
      _ = get_LLM_response(transcript.strip())
      t1 = time.time()
      logging.info(f"llm: finished in {t1 - t0:.2f}s")

      # ── terminate the LLM frame the *same* way ─────────────────────
      try:
          client_socket.sendall(frame_end)
      except BrokenPipeError:
          print("Client disconnected after LLM response.")
          return

    # loop exited cleanly → close socket
    print("Closing client socket")
    client_socket.close()


############################################
# Main functions
############################################

def main():
  global plot_list, selected_plots, groups, client_socket

  ip = "" # IP_ADDRESS
  port = 65431 # PORT_NUMBER

  traitfiles_path = "C:/Users/csuser/Documents/VR-BioTalk/PlotData/"
  plot_list = read_plot_files(traitfiles_path)
  get_LLM_response("Ignore this message, just return an empty tool call")
  stt_pipe = setup_STT()
  
  init_server(stt_pipe, ip, port)

if __name__ == "__main__":
  try:
        main()
  except KeyboardInterrupt:
    pass
