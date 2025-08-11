
from autogen import ConversableAgent,GroupChatManager,GroupChat
from tools_func_for_agent import calculate_new_lat_lon,WaypointTopAgentModel,WaypointLowAgentModel,RenderAgent,Set_Airport,save_waypoint_list_to_file,find_runwaynumber,fixwaypointbyHF
from autogen import runtime_logging


openai_model = "gpt-3.5-turbo-0125"  # Set your OpenAI model here
openai_api_key = ""  # Set your OpenAI API key here
openai_base_url = "" # Set your OpenAI base URL here


airport_str = Set_Airport("ZUUU")




WaypointDesign_Top_Inputget = ConversableAgent(
    name="WaypointDesign_Top_Inputget",
    system_message="you are the sid procedure top design agent input transfer"
    "The input of WaypointTopAgentModel function is as follows: sid_runway(str):sid_runway name,destination(str):destination name"
    "so_far_waypoints(list[float]):the design finished waypoint longitude and latitude [[lat1 (degree), lon1 (degree)], [lat2 (degree), lon2 (degree)],...], if no so far waypoints, so_far_waypoints: [];" 
    "Don't give judgement wheather finished design! just summary the input!"+"Only call WaypointTopAgentModel once per conversation."+ "runway latitude and longtitude:"+
    airport_str+
    "waypoint_start_lat(float): if so_far_waypoints is empty,it is runway latitude, else,the final waypoint latitude of so_far_waypoints,waypoint_start_lon(float):if so_far_waypoints is empty,it is runway longtitude, else,the final waypoint longtitude of so_far_waypoints"
    "when design 1st waypoint , so_far_waypoints is empty, waypoint_start_lat is runway latitude, waypoint_start_lon is runway longtitude,when design 2nd waypoint, so_far_waypoints include 1st waypoint latitude and longtitude, waypoint_start_lat is 1st waypoint latitude, waypoint_start_lon is 1st waypoint longtitude and so on."
    ,
    llm_config={"config_list":[{"model":openai_model,"api_key": openai_api_key,"base_url":openai_base_url}]},
     )

WaypointDesign_Top_Inputget.register_for_llm(name="WaypointTopAgentModel",description="Top Agent Design Model")(WaypointTopAgentModel)

WaypointDesign_Top_Exe = ConversableAgent(
    name="TopDesignAgentExe",
        llm_config={"config_list":[{"model":openai_model,"api_key": openai_api_key,"base_url":openai_base_url}]},
    human_input_mode="NEVER",
    )

WaypointDesign_Top_Exe.register_for_execution(name="WaypointTopAgentModel")(WaypointTopAgentModel)


WaypointDesign_Low_Inputget = ConversableAgent(
    name="WaypointDesign_Low_Inputget",
    system_message="you are the sid procedure waypoint design WaypointLowAgentModel input transfer."
    "the input of WaypointLowAgentModel function is as follows: meta_action(str):the roughly plan of next waypoint,for example:(1st waypoint:(north-east,0-10km));destination(str):destination name and relation and postition,for example:(name:LUVEN,relative position:176.73°,distance:134660.8m);obstacles(str):the name and postion of obstacles,for example:(name:光华杏林,relative position:213.35°,distance:755.4m),(name:*新塔台,relative position:58.9°,distance:1369.6m) and so on"
    "if arrival destination,you just tell other agents finished the design."
    "do not give or summary other information."
    "Call WaypointLowAgentModel only once per conversation",
    llm_config={"config_list":[{"model":openai_model,"api_key": openai_api_key,"base_url":openai_base_url}]
    },
    
    )

WaypointDesign_Low_Inputget.register_for_llm(name="WaypointLowAgentModel",description="Waypoint Agent Design Model")(WaypointLowAgentModel)

WaypointDesign_Low_Exe = ConversableAgent(
    name="WaypointDesign_Low_Exe",
    llm_config=False,
    human_input_mode="NEVER",
    )

WaypointDesign_Low_Exe.register_for_execution(name="WaypointLowAgentModel")(WaypointLowAgentModel)

CalculateAgent_Input = ConversableAgent(
    name="CalculateAgent_Input",
    system_message=
    "The function inputs as follows:origin_lat(float):the origin latitude,for 1st waypoint design is the runway latitude,for 2nd waypoint design is the 1st waypoint latitude and so on;origin_lon(float):the origin longitude,for 1st waypoint design is the runway longitude,for 2nd waypoint design is the 1st waypoint longitude and so on;bearing(float):the azimuth of the next waypoint,provided by WaypointDesignAgent,the unit of angle is degree;distance(float):the distance of the next waypoint,provided by WaypointDesignAgent,the unit of distance is m;"+ "runway latitude and longtitude:"+airport_str+
    "for example:{'origin_lat': 30.593333, 'origin_lon': 103.954167, 'bearing': 21.9, 'distance': 3551.4},summary the inputs as example format!! Not calculate!!!,transfer inputs to calculate_new_lat_lon function!!!!!",
    llm_config={"config_list":[{"model":openai_model,"api_key": openai_api_key,"base_url":openai_base_url}]},
    )

CalculateAgent_Input.register_for_llm(name="calculate_new_lat_lon",description="You are the input transfer of calculatenew_lat_lon function,.")(calculate_new_lat_lon)


CalculateAgent_Exe = ConversableAgent(
    name="CalculateAgent_Exe",
    llm_config=False,
    human_input_mode="NEVER",
    )

CalculateAgent_Exe.register_for_execution(name="calculate_new_lat_lon")(calculate_new_lat_lon)

FixWaypointAgent_Input = ConversableAgent(
    name="FixWaypointAgent_Input",
    system_message="You are the input transfer of fixwaypointbyHF function,get the inputs from other agents"
    "The function inputs as follows:action(str):fix or no fix,if fix, other inputs are needed;if no fix, other inputs can be null."
    "so_far_waypoints:the design finished waypoint longitude and latitude information.[[lat1 (degree), lon1 (degree)], [lat2 (degree), lon2 (degree)]...],include need fix waypoint"
     " last_waypoint_lat(float):the last waypoint latitude of fix waypoint;last_waypoint_lon(float):the last waypoint longitude of fix waypoint;fix_bearing(float):the bearing hunman feedback(float);fix_distance(float):the distance hunman feedback(float);"
    "just get the inputs of fixwaypointbyHF function,do not give or summary other information."
    "the input of user will like:no fix or 1stwaypoint fix,fix_bearing:21.9,fix_distance:3551.4;",
    llm_config={"config_list":[{"model":openai_model,"api_key": openai_api_key,"base_url":openai_base_url}],},
    )
FixWaypointAgent_Input.register_for_llm(name="fixwaypointbyHF",description="Understand feedback and extra the fix information from other agents.")(fixwaypointbyHF)

FixWaypointAgent_Exe = ConversableAgent(
    name="FixWaypointAgent",
    llm_config=False,
    human_input_mode="NEVER",
    )

FixWaypointAgent_Exe.register_for_execution(name="fixwaypointbyHF")(fixwaypointbyHF)



RenderAgent_Input = ConversableAgent(
    name="RenderAgent_Input",
    system_message="You are the input transfer of RenderAgent function."
    "The function inputs as follows:sid_runway_name(str):the name of sid runway,for example,RWY02R and so on;so_far_waypoints(list):the design finished waypoint longitude and latitude information.[[lat1 (degree), lon1 (degree)], [lat2 (degree), lon2 (degree)],...],not include runway init lat and lon,if no so far waypoints, so_far_waypoints: [];destinatin(str):the name of destiantion"
    "just summary the inputs for RenderAgent function, do not ask or give or summary other information.",
    llm_config={"config_list":[{"model":openai_model,"api_key": openai_api_key,"base_url":openai_base_url}]},
    
    )

RenderAgent_Input.register_for_llm(name="RenderAgent",description="Render the flight procedure when new waypoint design finished.")(RenderAgent)

RenderAgent_Exe = ConversableAgent(
    name="RenderAgent_Exe",
    llm_config=False,
    human_input_mode="NEVER",
    )

RenderAgent_Exe.register_for_execution(name="RenderAgent")(RenderAgent)



TaskManageAgent = ConversableAgent(
    name="TaskManageAgent",
     system_message="You are the task manager for SID flight procedure design, and you have two tasks: "
    "task 1:extract useful information from user's input,for example, the runway name(such as RWY02R), destination. "

    "task2:tell other agent agents design next waypoint until WaypointDesign_Top_Exe output finished design!do not give or summary other information!do not give juegement wheather finished design!"
    "do not output words like:TaskManageAgent"


    ,
    llm_config={"config_list":[{"model":openai_model,"api_key": openai_api_key,"base_url":openai_base_url}]},
    human_input_mode="NEVER",
    )

SaveWaypointAgent_Input = ConversableAgent(
    name="SaveWaypointAgent_Input",
    system_message=
    
    "You are the input transfer of save_waypoint_list_to_file function,get the inputs from agents to save_waypoint_list_to_file function."
    "The function inputs fromal as follows:so_far_waypoints(list[float]):the design finished waypoint longitude and latitude information.[[lat1 (degree), lon1 (degree)], [lat2 (degree), lon2 (degree)],...],for example:'so_far_waypoints':[[30.237866,106.855068],[30.416409,106.994775]],not include runway init lat and lon, if no so far waypoints, so_far_waypoints: [].procedure_name(str):the name of the procedure,for example, RUNWAY_02L_to_GURET,RUNWAY_02L_to_MUMGO and so on .do not give or summary other information."
    "summary the inputs like:{'so_far_waypoints':[[30.237866,106.855068],[30.416409,106.994775]],'procedure_name':'RUNWAY_02L_to_GURET'}"
    "do not ouput like The coordinates for the 1st waypoint from runway 02L to LUVEN are [30.622999, 103.968068].",
    llm_config={"config_list":[{"model":openai_model,"api_key": openai_api_key,"base_url":openai_base_url}]},
    
    )

SaveWaypointAgent_Input.register_for_llm(name="save_waypoint_list_to_file",description="You are the input transfer of save_waypoint_list_to_file function, extract the inputs for save_waypoint_list_to_file"
    "The function inputs as follows:so_far_waypoints(list[float]):the design finished waypoint longitude and latitude information.[[lat1 (degree), lon1 (degree)], [lat2 (degree), lon2 (degree)],...],not include runway init lat and lon, if no so far waypoints, so_far_waypoints: [].procedure_name(str):the name of the procedure,for example, RUNWAY_02L_to_GURET,RUNWAY_02L_to_MUMGO and so on .")(save_waypoint_list_to_file)

SaveWaypointAgent_Exe = ConversableAgent(
    name="SaveWaypointAgent_Exe",
    llm_config=False,
    human_input_mode="NEVER",)

SaveWaypointAgent_Exe.register_for_execution(name="save_waypoint_list_to_file")(save_waypoint_list_to_file)



UserProxyAgent = ConversableAgent(
    name="UserProxyAgent",
    llm_config=False,
    human_input_mode="NEVER",
    )

UserProxyAgent2 = ConversableAgent(
    name="UserProxyAgent2",
    llm_config=False,
    human_input_mode="ALWAYS",
    )

agents_list=[TaskManageAgent,WaypointDesign_Top_Inputget,WaypointDesign_Top_Exe,WaypointDesign_Low_Inputget,WaypointDesign_Low_Exe,CalculateAgent_Input,CalculateAgent_Exe,RenderAgent_Input,RenderAgent_Exe,SaveWaypointAgent_Input,SaveWaypointAgent_Exe]

group_chat = GroupChat(
    agents=agents_list,
    messages=[],
    speaker_selection_method = "round_robin",
    max_round=196
    )


group_chat_manager = GroupChatManager(
    groupchat = group_chat,
    llm_config={"config_list":[{"model":openai_model,"api_key": openai_api_key,"base_url":openai_base_url}]},
    human_input_mode="NEVER",
    
    )


# ZUUU
# eval_data = ["GURET-9W","LUVEN-9W","MUMGO-9W","LUVEN-8X","MUMGO-8X","UBRAB-8X","BOKIR-9Z","IDBOR-9Z"]
eval_data =  ["GURET-9W"]

# # #ZUCK
# eval_data = ["SOSLI-1Z","GUTVI-1Z","UNRIX-1Z","PINAB-1Z","SOSLI-2Z","GUTVI-2Z","UNRIX-2Z","PINAB-2Z","SOSLI-1Y","GUTVI-1Y","UNRIX-1Y","PINAB-1Y","SOSLI-2Y","GUTVI-2Y","UNRIX-2Y","PINAB-2Y","SOSLI-3Z","GUTVI-3Z","UNRIX-3Z","PINAB-3Z"]
# eval_data = ["SOSLI-2Z"]

# # ZUTF
# eval_data = ["SAGPI-9C","ATVAX-9C","LUVEN-9C","MUMGO-9C","LUVEN-9G","ATVAX-9G","UBRAB-9G","SAGPI-9G"]
# eval_data = ["BOKIR-9H"]




for agent in agents_list:
    agent.reset()

for eval_porcedure in eval_data:
    runtime_logging.start(logger_type="sqlite", config={"dbname": eval_porcedure})
    runway_number = find_runwaynumber(eval_porcedure)
    chat_result = UserProxyAgent.initiate_chat(
            group_chat_manager,
            message="I want to design a procedure from %s to %s."%(runway_number,eval_porcedure[0:5]),
            summary_method="last_msg",
            max_turns=80,            
    ) 

    runtime_logging.stop() 









