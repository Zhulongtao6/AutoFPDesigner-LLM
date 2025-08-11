





import math
from utils import *
from pydantic import BaseModel, Field
import openai
import simplekml
import config





def Set_Airport(airport_name:str):
    config.AIRPORT = airport_name
    Get_Navdata_Airport()
    airport_str = read_runwayder_forcal(airport_name)
    return airport_str


def calculate_new_lat_lon(origin_lat:float,origin_lon:float, bearing:float, distance:float) -> float:
    # 将角度转换为弧度
    bearing = math.radians(bearing)
    lat = math.radians(origin_lat)
    lon = math.radians(origin_lon)
    
    # 地球半径（单位：公里）
    R = 6371.0
    
    # 根据距离和半径计算角度
    angular_distance = distance/1000 / R
    
    # 计算新的纬度
    new_lat = math.asin(math.sin(lat) * math.cos(angular_distance) + 
                        math.cos(lat) * math.sin(angular_distance) * math.cos(bearing))
    
    # 计算新的经度
    new_lon = lon + math.atan2(math.sin(bearing) * math.sin(angular_distance) * math.cos(lat),
                               math.cos(angular_distance) - math.sin(lat) * math.sin(new_lat))
    
    # 将结果从弧度转换回角度
    new_lat = math.degrees(new_lat)
    new_lon = math.degrees(new_lon)
    
    return round(new_lat,6), round(new_lon,6)

class ExtendInputModel(BaseModel):
    sid_runway: str = Field(..., description="Runway identifier as a string.")
    destination: str = Field(..., description="Destination as a string.")
    waypoint_start_lat: float = Field(..., description="Latitude of the starting waypoint.")
    waypoint_start_lon: float = Field(..., description="Longitude of the starting waypoint.")
    so_far_waypoints: float = Field(..., description="List of floats representing waypoints visited so far.")

def ExtendInputFromUserToAgent(sid_runway: str,destination: str,waypoint_start_lat: float,waypoint_start_lon: float,so_far_waypoints: list)-> str:
    
    general_content = ''
    planning_sid_name = 'the planning sid procedure name:'
    sid_runway_c = 'sid runway:'
    destination_c = 'destination:'
    similar_procedure_1 = 'similar sid procedure path from same sid runway: '
    similar_procedure_2 = 'similar sid procedure path from same destination: '
    notable_obstacles = 'notable obstacles:'
    historical_planning = 'historical planning:'
    mission_goal = 'mission goal:'


    #planning_sid_name building
    for runway in list(config.RUNWAY_LIST.values()):
        if sid_runway[-3:] in runway["name"]:
            planning_sid_name += destination + runway["letter"] + '\\n'
            break
            
    

    #sid_runway building
    for runway in list(config.RUNWAY_LIST.values()):
        if sid_runway[-3:] in runway["name"]:
            runway_heading = 'runway heading:%s°,runway name:%s'%(runway["true_heading"],runway["name"][-3:]) + '\\n'
            break
    


    sid_runway_c = sid_runway_c + sid_runway +'\\n'+ runway_heading

    #destination building
    for waypoint in config.WAYPOINT_LIST:
        if destination == waypoint.name:
            destination_lat = waypoint.lat
            destination_lon = waypoint.lon
            break

    distance, bearing = waypoints_relative_position(waypoint_start_lat, waypoint_start_lon, destination_lat, destination_lon)
    if distance <= 200:
        # destination_c = destination_c + "(name:%s,relative position:%s°,distance:%sm)"%(destination,round(0,2),round(0,1)) + "\\n" + "arrive destination"
        destination_c = "arrive destination, finish design."
    else:
        destination_c = destination_c + "(name:%s,relative position:%s°,distance:%sm)"%(destination,round(bearing,2),round(distance,1)) + "\\n"


    #similar procedure building
    for runway in list(config.RUNWAY_LIST.values()):
        if sid_runway[-3:] in runway["name"]:
            procedure_name = destination + runway["letter"]
            break

    similar_procedure_1 += general_procedure_path(find_similar_procedure_from_sid_runway(procedure_name))
    similar_procedure_2 += general_procedure_path(find_similar_procedure_from_destination(procedure_name,sid_runway))


    #notable obstacles building
    for obstacle in config.OBSTACLE_LIST:
        distance_to_obs,bearing = waypoints_relative_position(waypoint_start_lat, waypoint_start_lon, obstacle.lat, obstacle.lon)
        if distance_to_obs <= 50000:
            distance_to_nowwpt = 0                  
            if len(so_far_waypoints) == 0:
                distance_to_nowwpt = 0
            else:
                for i in range(0,int(len(so_far_waypoints)-1)):
                    x1 = so_far_waypoints[i][0]
                    y1 = so_far_waypoints[i][1]
                    x2 = so_far_waypoints[i+1][0]
                    y2 = so_far_waypoints[i+1][1]
                    distance_to_nowwpt +=  haversine(x1, y1, x2, y2)*1000
            distance_all = distance_to_obs + distance_to_nowwpt

            if distance_all * 0.025 < obstacle.altitude:
                notable_obstacles = notable_obstacles + "(name:%s,relative position:%s°,distance:%sm)"%(obstacle.name,round(bearing,2),round(distance_to_obs,1))+ "\\n"
    if notable_obstacles == 'notable obstacles:':
        notable_obstacles += "No notable obstacles" + "\\n"


    #historical planning building
    if len(so_far_waypoints) == 0:
        historical_planning += "This is %s waypoint planning,no historical waypoints."%(find_squence(0)) + "\\n"
    else:
        for i in range(0,len(so_far_waypoints)-1):
            x1 = so_far_waypoints[i][0]
            y1 = so_far_waypoints[i][1]
            x2 = so_far_waypoints[i+1][0]
            y2 = so_far_waypoints[i+1][1]
            distance,bearing = waypoints_relative_position(x1, y1, x2, y2)
            historical_planning += "(%s waypoint:(%s,%s))"%(find_squence(i),find_heading(round(bearing,2)),find_distance(round(distance,1))) + "\\n"


    #mission goal building
    if len(so_far_waypoints) == 0:
        mission_goal += "plan 1st waypoint relative position based on aboved information\\nThink step by step." + "\\n"
    else:
        mission_goal += "plan %s waypoint relative position based on aboved information\\nThink step by step."%(find_squence(len(so_far_waypoints))) + "\\n"


    general_content = planning_sid_name + sid_runway_c + destination_c + similar_procedure_1 + similar_procedure_2 + notable_obstacles + historical_planning + mission_goal

    return general_content


def WaypointTopAgentModel(sid_runway: str,destination: str,waypoint_start_lat: float,waypoint_start_lon: float,so_far_waypoints: list)->str:

    model_input = ExtendInputFromUserToAgent(sid_runway,destination,waypoint_start_lat,waypoint_start_lon,so_far_waypoints)


    openai.api_key = "" # Set your OpenAI API key here
    openai.base_url = ""  # Set your OpenAI base URL here

    system_message = "\n**RNP SID Flight Procedure Path Top Designer**\nRole:You are the SID RNP Flight Procedure Path Top Designer, plan relative position and distance of next waypoint in sequence based on offered information. Avoid obstacles and close to destination. \n\nContext\n- Coordinates: X-axis is the east, Y-axis is the north, When planning the next waypoint you are at the last waypoint as the origin(0,0), heading=0 is north.\n\n-first waypoint restriction: The direction of the first waypoint should not exceed an angle of 15 degrees from the runway heading.\n -similar procedure: the similar sid runway procedure and the similar destination procedure can offer advice for your plan.\n-Objective:plan next waypoint in sequence based on offered information.\n\nInputs\n1.the planning sid procedure name:Unique identifier of sid procedure.\n2. sid runway: the name of sid runway and runway heading.\n3. destination: the name of terminal waypoint and relative position information.\n4. similar procedure: the most similar procedure path from same sid runway :Affect the planning of the initial few waypoints.\n5.the most similar procedure path from same destination:Affect the planning of the last few waypoints\n6.Notable Obstacles: the notable obstacles in 50 kilometers, which you should avoid them.\n historical planning:finshed waypoints\n7.Mission Goal:plan next waypoint based on offered information.\n Output:\n1.Thoughts:Write down the process of your thinking.\n2.Meta Action(MOST IMPORTANT): Relative position and distance of the next waypoint or finish sid procedure path design."


    completion = openai.chat.completions.create(

        model="" , # Plan Agent fine-tuned model name here

        messages=[
            {"role": "system", "content": system_message},
            {"role": "user", "content": model_input},
        ],
    )
    if completion is not None:
        return completion.choices[0].message.content



def WaypointLowAgentModel(meta_action:str,destination:str,obstacles:str)->str:

    if 'arrive destination' in meta_action:
        return 'The flight path has been rendered successfully, use Google Earth to open the KML file to view the flight path and protection area.'


    openai.api_key = "" # Set your OpenAI API key here
    openai.base_url = ""  # Set your OpenAI base URL here

    system_message="\n**RNP SID Flight Procedure Path Lower Waypoint Designer**\nRole:You are the SID RNP Flight Procedure Path Lower Designer, plan accurate position of next waypoint based on the meta action given by Top agent and other information. Avoid obstacles and close to destination. \n\nContext\n- Coordinates: X-axis is the east, Y-axis is the north, When planning the next waypoint you are at the last waypoint as the origin(0,0).\n-Objective:plan next waypoint accurate position based on offered information.\n\nInputs:1.Meta Action(IMPORTANT):the rough azimuth and distance of next waypoint, which provide reference for next accurate palnning of next waypoint. \n2.destination: the azimuth and distance of the destination, you should close to it. \n3.Notable Obstacles: the notable obstacles in 50 kilometers, which you should avoid them.\n4.Mission Goal:plan next waypoint accurate position based on offered information\nOutputs:1.Thoughts:Write down the process of your thinking.\n2.Accurate waypoint position:the accurate aazimuth!! and distance of next waypoint!! (Important)only only only one waypoint each time!!!"

    content_meta_action = "meta Action:%s"%(meta_action) + "\n"
    content_destination = "destination:%s"%(destination) + "\n"
    content_notable_obstacles = "notable obstacles:%s"%(obstacles) + "\n"
    content_mission_goal = "mission goal:plan %s waypoint accurate position based on aboved information"%(meta_action[0:3]) + "\n"
    
    model_input = content_meta_action + content_destination + content_notable_obstacles + content_mission_goal + "Think step by step."
    


    completion = openai.chat.completions.create(

        model="" , # Waypoint Agent fine-tuned model name here

        messages=[
            {"role": "system", "content": system_message},
            {"role": "user", "content": model_input},
        ],
    )
    if completion is not None:
        return completion.choices[0].message.content
    
def RenderAgent(sid_runway_name:str,so_far_waypoints:list,destination:str):
    route_kml_name = sid_runway_name+destination+"Route.kml"
    protection_kml_name = sid_runway_name+destination+"Protection.kml"


    der_lat,der_lon = find_der_waypoint(sid_runway_name)
    waypoints_high = []
    high = 5 + 512.4
    der_so_far_waypoints = []
    der_so_far_waypoints.append([der_lat,der_lon])
    der_so_far_waypoints.extend(so_far_waypoints)
    waypoints_high.append(high)

    for i in range(0,len(der_so_far_waypoints)-1):
        distance = haversine(der_so_far_waypoints[i][0],der_so_far_waypoints[i][1],der_so_far_waypoints[i+1][0],der_so_far_waypoints[i+1][1])*1000
        high += distance * 0.033
        waypoints_high.append(high)

    main_protect_one_side,main_protect_other_side,sub_protect_one_side,sub_protect_other_side,main_high_list,sub_high_list = cal_protect_zero(sid_runway_name,so_far_waypoints)


    
    create_flight_path_kml(route_kml_name,der_so_far_waypoints,waypoints_high,destination)
    create_flight_protect_zero(protection_kml_name,main_protect_one_side,main_protect_other_side,sub_protect_one_side,sub_protect_other_side,main_high_list,sub_high_list)

    return 'The flight path has been rendered, use Google Earth to open the KML file to view the flight path and protection area.'


def create_flight_path_kml(filename,waypoints, waypoints_high,destination):
    kml = simplekml.Kml()

    # 绘制航路线
    linestring = kml.newlinestring(name="Flight Path")
    # 确保坐标顺序为经度, 纬度, 高度
    linestring.coords = [(wp[1], wp[0], alt) for wp, alt in zip(waypoints, waypoints_high)]
    linestring.style.linestyle.width = 2
    linestring.style.linestyle.color = simplekml.Color.red
    linestring.altitudemode = simplekml.AltitudeMode.absolute


    # 标记航路点
    for wp, alt in zip(waypoints, waypoints_high):
        pnt = kml.newpoint()
        # 确保坐标顺序为经度, 纬度, 高度
        pnt.coords = [(wp[1], wp[0], alt)]
        pnt.style.iconstyle.icon.href = 'http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png'
        pnt.style.iconstyle.scale = 1.2  # 可调整标记的大小
        pnt.altitudemode = simplekml.AltitudeMode.absolute


    #绘制终点

    destination_wpt = find_destination_latlon(destination)
    destination_high = waypoints_high[-1] + haversine(waypoints[-1][0],waypoints[-1][1],destination_wpt[0],destination_wpt[1])*1000*0.033
    pnt = kml.newpoint()
    pnt.coords = [(destination_wpt[1], destination_wpt[0], destination_high)]
    pnt.style.iconstyle.icon.href = 'http://maps.google.com/mapfiles/kml/shapes/star.png'
    pnt.style.iconstyle.scale = 1.2  # 可调整标记的大小
    pnt.altitudemode = simplekml.AltitudeMode.absolute
    pnt.name = destination


    # 保存KML文件
    kml.save(filename)

def create_flight_protect_zero(kml_name,main_protect_one_side,main_protect_other_side,sub_protect_one_side,sub_protect_other_side,main_high_list,sub_high_list):


    kml = simplekml.Kml()
    polygon = kml.newpolygon(name="main_protect_area")
    polygon.altitudemode  = simplekml.AltitudeMode.relativetoground
    all_coords = []
    for coord, height in zip(main_protect_one_side, main_high_list):
        all_coords.append((coord[1], coord[0], height))  # 交换 lat 和 lon，并添加高度

    for coord, height in zip(reversed(main_protect_other_side), reversed(main_high_list)):
        all_coords.append((coord[1], coord[0], height))  # 交换 lat 和 lon，并添加高度

    all_coords.append(all_coords[0])  # 闭合多边形

    # 设置多边形的坐标
    polygon.outerboundaryis = all_coords

    # 设置多边形的样式，包括颜色和透明度
    # 使用 simplekml.Color类来设置透明度和颜色
    # 下面的例子中使用的是 50% 透明度的绿色
    polygon.style.polystyle.color = simplekml.Color.changealphaint(120, simplekml.Color.green)

    # 可以设置线条样式（可选）
    polygon.style.linestyle.color = simplekml.Color.green  # 边框颜色
    polygon.style.linestyle.width = 5  # 边框宽度



    #副区绘制
    polygon_sub_one_side = kml.newpolygon(name="sub_protect_area")
    polygon_sub_one_side.altitudemode  = simplekml.AltitudeMode.relativetoground
    all_coords_sub_one_side = []
    for coord, height in zip(sub_protect_one_side, sub_high_list):
        all_coords_sub_one_side.append((coord[1], coord[0], height))  # 交换 lat 和 lon，并添加高度
    for coord,height in zip(reversed(main_protect_one_side),reversed(main_high_list)):
        all_coords_sub_one_side.append((coord[1], coord[0], height))  # 交换 lat 和 lon，并添加高度

    all_coords_sub_one_side.append(all_coords_sub_one_side[0])  # 闭合多边形

    # 设置多边形的坐标
    polygon_sub_one_side.outerboundaryis = all_coords_sub_one_side
    polygon_sub_one_side.style.polystyle.color = simplekml.Color.changealphaint(80, simplekml.Color.green)

    # 可以设置线条样式（可选）
    polygon_sub_one_side.style.linestyle.color = simplekml.Color.green  # 边框颜色
    polygon_sub_one_side.style.linestyle.width = 5  # 边框宽度


    polygon_sub_other_side = kml.newpolygon(name="sub_protect_area")
    polygon_sub_other_side.altitudemode  = simplekml.AltitudeMode.relativetoground
    all_coords_sub_other_side = []            
    for coord, height in zip(sub_protect_other_side, sub_high_list):
        all_coords_sub_other_side.append((coord[1], coord[0], height))  # 交换 lat 和 lon，并添加高度
    for coord,height in zip(reversed(main_protect_other_side),reversed(main_high_list)):
        all_coords_sub_other_side.append((coord[1], coord[0], height))
    
    all_coords_sub_other_side.append(all_coords_sub_other_side[0])  # 闭合多边形

    # 设置多边形的坐标
    polygon_sub_other_side.outerboundaryis = all_coords_sub_other_side
    polygon_sub_other_side.style.polystyle.color = simplekml.Color.changealphaint(80, simplekml.Color.green)
    
    # 可以设置线条样式（可选）                       
    polygon_sub_other_side.style.linestyle.color = simplekml.Color.green  # 边框颜色
    polygon_sub_other_side.style.linestyle.width = 5  # 边框宽度

   

    # 保存KML文件
    kml.save(kml_name)


def Makefile4Validation(sid_runway:str,so_far_waypoints:str):
    #生成bl想定文件
    Generateblscn(sid_runway,so_far_waypoints)


def calculate_frechet_distance(path_A, path_B):
    import numpy as np
    from scipy.spatial.distance import euclidean
    from scipy.spatial.distance import cdist

    # Dynamic programming to calculate the discrete Frechet distance
    def frechet_rec(CA, i, j, P, Q):
        if CA[i, j] > -1:
            return CA[i, j]
        elif i == 0 and j == 0:
            CA[i, j] = euclidean(P[0], Q[0])
        elif i > 0 and j == 0:
            CA[i, j] = max(frechet_rec(CA, i-1, 0, P, Q), euclidean(P[i], Q[0]))
        elif i == 0 and j > 0:
            CA[i, j] = max(frechet_rec(CA, 0, j-1, P, Q), euclidean(P[0], Q[j]))
        elif i > 0 and j > 0:
            CA[i, j] = max(min(frechet_rec(CA, i-1, j, P, Q), frechet_rec(CA, i-1, j-1, P, Q), frechet_rec(CA, i, j-1, P, Q)), euclidean(P[i], Q[j]))
        else:
            CA[i, j] = float('inf')
        return CA[i, j]

    # Initialization of the matrix for memoization
    len_P = len(path_A)
    len_Q = len(path_B)
    CA = np.full((len_P, len_Q), -1.0)

    # Compute the Frechet distance
    return frechet_rec(CA, len_P-1, len_Q-1, path_A, path_B)


def read_runwayder_forcal(runway_name:str)->str:
    
    str = "The initial longitude and latitude of the runway are:"
    for runway in list(config.RUNWAY_LIST.values()):
        der_lat = round(dms_to_dd(runway["der_lat"]),6)
        der_lon = round(dms_to_dd(runway["der_lon"]),6)
        str += runway['name'] + ":%s,%s;"%(der_lat,der_lon)        
            
    return str


def save_waypoint_list_to_file(so_far_waypoints:list, procedure_name:str)->str:

    with open("./PaperMetric/data/%s/%s"%(config.AIRPORT,procedure_name)+".txt", 'w') as f:
        for waypoint in so_far_waypoints:
            f.write(f'{waypoint[0]},{waypoint[1]}\n')

    der_lat,der_lon = find_der_waypoint(procedure_name[0:10])
    so_far_waypoints.insert(0,[der_lat,der_lon])

    return Reflect(so_far_waypoints)

    

def judge_terminal_tool(distodestination:str)->str:
    if distodestination<500:
        return "distance < 500. finished design."
    else:
        return "distance > 500. design next waypoint."


def find_runwaynumber(procedure_name):
    for runway in list(config.RUNWAY_LIST.values()):
        if procedure_name[-2:] in runway["letter"]:
            return runway["name"][-3:]
        
def save_chat(content,procedure_name:str):
    with open("./PaperMetric/data/%s/%s_chat"%(config.AIRPORT,procedure_name)+".txt", 'a') as f:
        f.write(content)
    return "chat has been saved."


def general_procedureclass_from_list(so_far_waypoints:list):
    all_waypoints = []
    all_legs = []
    for i in range(0,len(so_far_waypoints)):
        lat = so_far_waypoints[i][0]
        lon = so_far_waypoints[i][1]
        waypoint = Waypoint()
        waypoint.lat = lat
        waypoint.lon = lon
        all_waypoints.append(waypoint)
    
    for i in range(0,len(all_waypoints)-1):
        leg = Leg()
        leg.waypoint_start = all_waypoints[i]
        leg.waypoint_end = all_waypoints[i+1]
        all_legs.append(leg)

    procedure = Procedure()
    procedure.legs = all_legs

    return procedure


def Reflect(so_far_waypoints:list):
    #检测当前程序的安全性
    procedure = general_procedureclass_from_list(so_far_waypoints)
    procedure.update()
    for leg in procedure.legs:
        dangerobstacle_list,_,_ = cal_obstacleiscross(leg)
        if len(dangerobstacle_list) == 0:
            return "This leg is safe, go on design next waypoint."
        else:
            obstacle_str = ''

            for obstacle in dangerobstacle_list:
                distance,bearing = waypoints_relative_position(leg.waypoint_start.lat,leg.waypoint_start.lon,obstacle.lat,obstacle.lon)

                obstacle_str += "(name:%s,relative position:%s°,distance:%sm)"%(obstacle.name,round(bearing,2),round(distance,1))+ "\\n"
            return "dangerous obstacle:" + obstacle_str
            
def fixwaypointbyHF(action:str,so_far_waypoints:list=None,last_waypoint_lat:float=None,last_waypoint_lon:float=None,fix_bearing:float=None,fix_distance:float=None)->str:
    if action == "fix":
        lat,lon = calculate_new_lat_lon(last_waypoint_lat,last_waypoint_lon,fix_bearing,fix_distance)
        so_far_waypoints.remove(so_far_waypoints[so_far_waypoints.index([last_waypoint_lat,last_waypoint_lon])+1])
        if [last_waypoint_lat,last_waypoint_lon] == so_far_waypoints[-1]:
            so_far_waypoints.append([lat,lon])
        else:
            so_far_waypoints.insert(so_far_waypoints.index([last_waypoint_lat,last_waypoint_lon])+1,[lat,lon])
        return "waypoint has been fixed, new so_far_waypoints:%s"%(so_far_waypoints)
    if action == "no fix":
        return "no fix waypoint, go no design"


if __name__ == "__main__":
    


    Set_Airport("ZUUU")
    sid_runway = "02R"
    destination = "BOKIR"
    waypoint_start_lat = 30.549167
    waypoint_start_lon = 103.950556
    so_far_waypoints = []
    WaypointTopAgentModel(sid_runway,destination,waypoint_start_lat,waypoint_start_lon,so_far_waypoints)




    




    
    


