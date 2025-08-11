import math
import json
from datetime import datetime, timedelta
import config
import numpy as np



def Get_Navdata_Airport():
    WAYPOINT_LIST = read_waypoint(config.AIRPORT)
    config.WAYPOINT_LIST = WAYPOINT_LIST
    OBSTACLE_LIST = read_obstacle(config.AIRPORT)
    config.OBSTACLE_LIST = OBSTACLE_LIST
    Exp_Memory,ALL_USE_PROCEUDRE = read_Expmemory(config.AIRPORT)
    config.EXP_MEMORY = Exp_Memory
    config.ALL_USE_PROCEDURE = ALL_USE_PROCEUDRE
    PROCEDURE_LIST = read_porcedure(config.AIRPORT)
    config.PROCEDURE_LIST = PROCEDURE_LIST
    RUNWAY_LIST = read_runway(config.AIRPORT)
    config.RUNWAY_LIST = RUNWAY_LIST
    

    

def dms_to_dd(dms_str):
    """将度分秒格式转换为十进制度格式"""
    d, m, s = dms_str.replace('°', ' ').replace('\'', ' ').replace('"', ' ').split()
    dd = float(d) + float(m)/60 + float(s)/3600
    return dd

class Waypoint:
    def __init__(self,name, lat_dd, lon_dd):
        self.name = name
        self.lat = lat_dd
        self.lon = lon_dd

class Leg:
    def __init__(self, number, type, fixwaypoint, flyover, magnetic_course, turn_direction, altitude, speed, vpatch, performance):
        self.number = number
        self.type = type
        self.fixwaypoint = fixwaypoint
        self.flyover = flyover
        self.magnetic_course = magnetic_course
        self.turn_direction = turn_direction
        self.altitude = altitude
        self.speed = speed
        self.vpatch = vpatch
        self.performance = performance

class Procedure:
    def __init__(self, name, type):
        self.name = name
        self.type = type
        self.legs = []
        self.leg_number = 0

    def add_leg(self, leg):
        self.legs.append(leg)
        self.leg_number += 1

class Obstacle:
    def __init__(self, name, obstype, magnetic_bearing, distance, lat, lon, altitude, important):
        self.name = name
        self.obstype = obstype
        self.magnetic_bearing = magnetic_bearing
        self.distance = distance
        self.lat = lat
        self.lon = lon
        self.altitude = altitude
        self.important = important


def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance in kilometers between two points 
    on the earth (specified in decimal degrees)
    """
    # 将十进制度数转换为弧度
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])

    # Haversine 公式
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a)) 
    r = 6371 # 地球平均半径，单位为公里
    return c * r 

def calculate_bearing(lat1, lon1, lat2, lon2):
    """
    Calculate the bearing (direction) between two points on the earth
    """
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])

    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - (math.sin(lat1) * math.cos(lat2) * math.cos(dlon))

    initial_bearing = math.atan2(x, y)
    initial_bearing = math.degrees(initial_bearing)
    compass_bearing = (initial_bearing + 360) % 360

    return compass_bearing

def waypoints_relative_position(lat1, lon1, lat2, lon2):
    """
    Calculate the relative position between two waypoints
    """
    distance = haversine(lat1, lon1, lat2, lon2)
    bearing = calculate_bearing(lat1, lon1, lat2, lon2)
    return distance*1000, bearing


def read_waypoint(airport):
    """从文件中读取 JSON 数据并创建 Waypoint 对象列表"""
    json_file = './data/%s/waypoint.json'%(airport)
    with open(json_file, 'r',encoding="utf-8") as file:
        json_data = json.load(file)
    
    waypoints = []
    for name, coords in json_data.items():
        lat_dd = dms_to_dd(coords['lat'])
        lon_dd = dms_to_dd(coords['lon'])
        waypoint = Waypoint(name, lat_dd, lon_dd)
        waypoints.append(waypoint)
    return waypoints

def read_obstacle(airport):
    """从文件中读取 JSON 数据并创建 Obstacle 对象列表"""
    json_files = ['./data/%s/OBS.json'%(airport), './data/%s/OBS1.json'%(airport)]
    obstacles = []
    # runway = read_runway(airport)
    # airport_alt = runway[0]["altitude"]
    for json_file in json_files:
        with open(json_file, 'r',encoding="utf-8") as file:
            json_data = json.load(file)
            for key, data in json_data.items():
                lat_dd = dms_to_dd(data['coordinates']['lat'])
                lon_dd = dms_to_dd(data['coordinates']['lon'])
                obstacle = Obstacle(
                    data['name'], data['obstype'], data['magnetic_bearing'],
                    data['distance'], lat_dd, lon_dd, data['altitude']-512.4,
                    data['important']
                )
                obstacles.append(obstacle)
    return obstacles

def read_porcedure(airport):
    """从文件中读取 JSON 数据并创建 Procedure 对象列表"""
    procedures = []
    json_file = './data/%s/procedure_sid.json'%(airport)
    with open(json_file, 'r',encoding="utf-8") as file:
        json_data = json.load(file)
        for key, data in json_data.items():
            if data['name'] in config.ALL_USE_PROCEDURE:
                legtypes = []
                for leg_key, leg_data in data['legs'].items():
                    legtypes.append(leg_data['type'])

                if 'CA' not in legtypes and 'VA' not in legtypes:
                    procedure = Procedure(data['name'], data['type'])
                    for leg_key, leg_data in data['legs'].items():
                        leg_number = int(leg_key.replace('leg', ''))
                        leg = Leg(leg_number, leg_data['type'], leg_data.get('fixwaypoint', ''),
                                leg_data.get('flyover', ''), leg_data.get('magnetic_course', ''),
                                leg_data.get('turn_direction', ''), leg_data.get('altitude', ''),
                                leg_data.get('speed', ''), leg_data.get('VPA/TCH', ''), leg_data.get('performance', ''))
                        procedure.add_leg(leg)

                    procedures.append(procedure)
    return procedures

def read_runway(airport):
    """从文件中读取 JSON 数据并创建 Runway 对象列表"""
    json_file = './data/%s/RUNWAYINFO.json'%(airport)
    with open(json_file, 'r',encoding="utf-8") as file:
        json_data = json.load(file)
    return json_data

def read_Expmemory(airport):
    """从文件中读取 JSON 数据并创建 Exp_Memory 列表"""
    json_file = './data/%s/ExpProcedure.json'%(airport)
    with open(json_file, 'r',encoding="utf-8") as file:
        json_data = json.load(file)
    Expmemory_NAME = json_data["ExpProcedure"]
    ALL_USE_PROCEDURE_NAME = json_data["ALL_USE_PROCEDURE"]
    return Expmemory_NAME,ALL_USE_PROCEDURE_NAME




def find_squence(i):
    if i == 0:
        return '1st'
    elif i == 1:
        return '2nd'
    elif i == 2:
        return '3rd'
    else:
        return '%sth'%(i+1)
def find_heading(bearing):
    if 0 <= bearing < 45:
        return '0~45°'
    elif 45 <= bearing < 90:
        return '45~90°'
    elif 90 <= bearing < 135:
        return '90~135°'
    elif 135 <= bearing < 180:
        return '135~180°'
    elif 180 <= bearing < 225:
        return '180~225°'
    elif 225 <= bearing < 270:
        return '225~270°'
    elif 270 <= bearing < 315:
        return '270~315°'
    elif 315 <= bearing < 360:
        return '315~360°'
    
def find_distance(distance):
    if 0 <= distance <= 10000:
        return '0-10km'
    elif 10000 < distance <= 20000:
        return '10-20km'
    elif 20000 < distance <= 30000:
        return '20-30km'
    elif 30000 < distance <= 50000:
        return '30-50km'
    else:
        return '50+km'


def find_similar_procedure_from_sid_runway(procedure_name):


    same_sid_runway = []
    for memory_pro in config.EXP_MEMORY:
        if procedure_name[-2:] == memory_pro[-2:]:
            same_sid_runway.append(memory_pro)
    #选取同一离场跑道中终点最相近的程序
    origin_procedure_destination = procedure_name[0:5]
    same_sid_runway_destination = []
    for same_sid_procedure in same_sid_runway:
        same_sid_runway_destination.append(same_sid_procedure[0:5])
    same_sid_runway_destination_dis = []
    for destination in same_sid_runway_destination:
        for waypoint in config.WAYPOINT_LIST:
            if destination == waypoint.name:
                x1 = waypoint.lat
                y1 = waypoint.lon
                break
        for waypoint in config.WAYPOINT_LIST:
            if origin_procedure_destination== waypoint.name:
                x2 = waypoint.lat
                y2 = waypoint.lon
                break
        dis = haversine(x1,y1,x2,y2)
        same_sid_runway_destination_dis.append(dis)
    if len(same_sid_runway_destination_dis) == 0:
        return []
    else:
        min_dis = min(same_sid_runway_destination_dis)
        most_similar_index = same_sid_runway_destination_dis.index(min_dis)
        most_same_procedure = same_sid_runway[most_similar_index]
        return most_same_procedure


def find_similar_procedure_from_destination(procedure_name,sid_runway):
    same_destination = []
    for memory_pro in config.EXP_MEMORY:
        if procedure_name[0:5] == memory_pro[0:5]:
            same_destination.append(memory_pro)


    for runway in list(config.RUNWAY_LIST.values()):
        if sid_runway[-3:] in runway['name']:
            origin_procedure_heading = runway['true_heading']
            break
    
    delta_heading_list = []
    for same_destination_procedure in same_destination:

        for runway in list(config.RUNWAY_LIST.values()):
            if same_destination_procedure[-1] in runway['letter']:
                same_destination_heading = runway['true_heading']
                break
        delta_heading = abs(float(origin_procedure_heading) - float(same_destination_heading))
        if delta_heading > 180:
            delta_heading = 360 - delta_heading
        delta_heading_list.append(delta_heading)
    if len(delta_heading_list) == 0:
        return []
    else:
        min_delta_heading = min(delta_heading_list)
        most_same_index = delta_heading_list.index(min_delta_heading)
        most_same_destination = same_destination[most_same_index]    

    return most_same_destination

def general_procedure_path(origin_procedure_name):
    if len(origin_procedure_name) == 0:
        return "None\n"
    else:
        procedure_path = ''
        for procedure in config.PROCEDURE_LIST:
            if procedure.name == origin_procedure_name:
                procedure_path += 'sid runway:%s,destination:%s,procedure path:'%(procedure.type[3:6],procedure.name[0:5])
                origin_procedure_entity = procedure
                break

        destination_name = origin_procedure_entity.name[0:5]
        for waypoint in config.WAYPOINT_LIST:
            if destination_name == waypoint.name:
                destination_lat = waypoint.lat
                destination_lon = waypoint.lon
                break

        for i in range(0,len(origin_procedure_entity.legs)):

            if i == len(origin_procedure_entity.legs)-1:
                procedure_path += '(%s waypoint:arrival destination!)\n'%(find_squence(i))
            else:
                a_waypoint = procedure.legs[i].fixwaypoint
                for waypoint in config.WAYPOINT_LIST:
                    if a_waypoint == waypoint.name:
                        x1 = waypoint.lat
                        y1 = waypoint.lon
                        break

                b_waypoint = procedure.legs[i+1].fixwaypoint
                for waypoint in config.WAYPOINT_LIST:
                    if b_waypoint == waypoint.name:
                        x2 = waypoint.lat
                        y2 = waypoint.lon
                        break
                distance, bearing = waypoints_relative_position(x1, y1, x2, y2)
                distance_to_destination, bearing_to_destination = waypoints_relative_position(x1, y1, destination_lat, destination_lon)
                procedure_path += '(%s waypoint,dis to destination:%s,meta action:(%s,%s)),'%(find_squence(i),round(distance_to_destination,1),find_heading(round(bearing,2)),find_distance(round(distance,1)))
        
        return procedure_path

def nm2m(nm):
    return nm * 1852

def m2ft(m):
    return m * 3.28084


def cal_protect_zero(sid_runway_name,so_far_waypoints):
    """
    保护区的计算包含了初始航段的假象保护区，以及后续航段的保护区
    这样一个航段的保护区由主区副区两部分共八个点组成
    """
    RNP = 1

    der_lat, der_lon = find_der_waypoint(sid_runway_name)

    
    cal_waypoints = []
    cal_waypoints.append([der_lat,der_lon])
    cal_waypoints.extend(so_far_waypoints)
    main_protect_one_side = []
    main_protect_other_side = []
    sub_protect_one_side = []
    sub_protect_other_side = []
    main_high = 5
    sub_high = 5
    main_high_list = []
    sub_high_list = []
    for i in range(len(cal_waypoints)-1):
        lat1 = cal_waypoints[i][0]
        lon1 = cal_waypoints[i][1]
        lat2 = cal_waypoints[i+1][0]
        lon2 = cal_waypoints[i+1][1]

        #计算两个航路点之间的距离
        distance = haversine(lat1, lon1, lat2, lon2)  #km

        #主区经纬度计算
        point1, point2 = calculate_perpendicular_points(lat2, lon2, lat1, lon1, nm2m(RNP))
        point3, point4 = calculate_perpendicular_points(lat1, lon1, lat2, lon2, nm2m(RNP))
        
        main_protect_one_side.append(point1)
        main_protect_one_side.append(point4)
        main_protect_other_side.append(point2)
        main_protect_other_side.append(point3)
        main_high_list.append(main_high)
        main_high += distance*1000*0.028
        main_high_list.append(main_high)



        #副区经纬度计算
        point5, point6 = calculate_perpendicular_points(lat2, lon2, lat1, lon1, nm2m(2*RNP))
        point7, point8 = calculate_perpendicular_points(lat1, lon1, lat2, lon2, nm2m(2*RNP))

        
        sub_protect_one_side.append(point5)
        sub_protect_one_side.append(point8)
        sub_protect_other_side.append(point6)
        sub_protect_other_side.append(point7)
        sub_high_list.append(sub_high)
        sub_high += distance*1000*0.033
        sub_high_list.append(sub_high)

    return main_protect_one_side,main_protect_other_side,sub_protect_one_side,sub_protect_other_side,main_high_list,sub_high_list 
    
    



def calculate_perpendicular_points(latA, lonA, latB, lonB, distance):
    """
    计算AB线段B点两侧距离为distance的两个点坐标
    输入输出的单位都为度
    """
    # 将经纬度转换为弧度
    latA, lonA, latB, lonB = map(math.radians, [latA, lonA, latB, lonB])
    
    # 地球半径 (米)
    R = 6371000
    
    # 计算AB的方位角
    dLon = lonB - lonA
    x = math.sin(dLon) * math.cos(latB)
    y = math.cos(latA) * math.sin(latB) - math.sin(latA) * math.cos(latB) * math.cos(dLon)
    bearing = math.atan2(x, y)
    
    # 计算垂直于AB的方位角
    perpendicular_bearing1 = (bearing + math.pi/2) % (2 * math.pi)
    perpendicular_bearing2 = (bearing - math.pi/2) % (2 * math.pi)
    
    # 计算新的点坐标
    def new_coordinates(lat, lon, bearing, distance):
        new_lat = math.asin(math.sin(lat) * math.cos(distance/R) + math.cos(lat) * math.sin(distance/R) * math.cos(bearing))
        new_lon = lon + math.atan2(math.sin(bearing) * math.sin(distance/R) * math.cos(lat), 
                                   math.cos(distance/R) - math.sin(lat) * math.sin(new_lat))
        return (math.degrees(new_lat), math.degrees(new_lon))
    
    point1 = new_coordinates(latB, lonB, perpendicular_bearing1, distance)
    point2 = new_coordinates(latB, lonB, perpendicular_bearing2, distance)
    
    return point1, point2

def find_der_waypoint(sid_runway_name):

    
    for runway in config.RUNWAY_LIST.values():
        if sid_runway_name[-2:] == runway['name'][-2:]:
            der_lat = runway['der_lat']
            der_lon = runway['der_lon']
            break
    
    return dms_to_dd(der_lat), dms_to_dd(der_lon)

def find_sidrunway_latlon(sid_runway_name):

    for runway in list(config.RUNWAY_LIST.values()):
        if sid_runway_name[-2:] == runway['name'][-2:]:
            runway_lat = runway['lat']
            runway_lon = runway['lon']
            break
    return dms_to_dd(runway_lat), dms_to_dd(runway_lon)

def find_destination_latlon(destination_name):
    for waypoint in config.WAYPOINT_LIST:
        if destination_name == waypoint.name:
            return waypoint.lat,waypoint.lon
    

def calculate_new_point(lat, lon, bearing, distance):
    """根据起点、方位角和距离计算新点的经纬度"""
    R = 6371000  # 地球半径，单位为米
    bearing = math.radians(bearing)  # 转换为弧度
    lat = math.radians(lat)
    lon = math.radians(lon)
    
    new_lat = math.asin(math.sin(lat) * math.cos(distance / R) +
                        math.cos(lat) * math.sin(distance / R) * math.cos(bearing))
    new_lon = lon + math.atan2(math.sin(bearing) * math.sin(distance / R) * math.cos(lat),
                               math.cos(distance / R) - math.sin(lat) * math.sin(new_lat))
    
    return math.degrees(new_lat), math.degrees(new_lon)

def calculate_base_points(lat1, lon1, lat2, lon2, width):
    """计算直角梯形下底两点的经纬度"""
    # 计算两点间的中点
    latM = (lat1 + lat2) / 2
    lonM = (lon1 + lon2) / 2
    
    # 计算方位角和距离
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dLon = lon2 - lon1
    Bx = math.cos(lat2) * math.cos(dLon)
    By = math.cos(lat2) * math.sin(dLon)
    latM_rad = math.atan2(math.sin(lat1) + math.sin(lat2),
                          math.sqrt((math.cos(lat1) + Bx) ** 2 + By ** 2))
    lonM_rad = lon1 + math.atan2(By, math.cos(lat1) + Bx)
    
    # 计算垂直偏移的方位角
    angle_rad = math.atan2(By, Bx)
    perpendicular_angle1 = math.degrees(angle_rad + math.pi / 2)
    perpendicular_angle2 = math.degrees(angle_rad - math.pi / 2)
    
    # 垂直偏移距离（高度）由梯形的几何关系计算得出
    h = width / (2 * math.tan(math.radians(15)))  # 直角腰的长度
    
    # 计算下底两点
    point1 = calculate_new_point(math.degrees(latM_rad), math.degrees(lonM_rad), perpendicular_angle1, h)
    point2 = calculate_new_point(math.degrees(latM_rad), math.degrees(lonM_rad), perpendicular_angle2, h)
    
    return point1, point2


def Generateblscn(runway_name,so_far_waypoints):
    #生成bluesky可以加载的想定文件


    der_lat,der_lon = find_der_waypoint(runway_name)
    waypoints_high = []
    high = 5 
    der_so_far_waypoints = []
    der_so_far_waypoints.append([der_lat,der_lon])
    der_so_far_waypoints.extend(so_far_waypoints)
    waypoints_high.append(high)

    for i in range(0,len(der_so_far_waypoints)-1):
        distance = haversine(der_so_far_waypoints[i][0],der_so_far_waypoints[i][1],der_so_far_waypoints[i+1][0],der_so_far_waypoints[i+1][1])*1000
        high += distance * 0.033
        waypoints_high.append(m2ft(high))
    

    time_str = "00:00:00.00"
    airplane_acid = "1"
    airplane_start = find_sidrunway_latlon(runway_name)

    cre_str = time_str+">"+"cre %s a320 %s %s 22.2 0 0"%(airplane_acid,airplane_start[0],airplane_start[1])


    time_obj = datetime.strptime(time_str, "%H:%M:%S.%f")
    # 在时间上增加一秒
    new_time_obj = time_obj + timedelta(seconds=2)  
    # 将新的时间对象转换回字符串格式
    time_str = new_time_obj.strftime("%H:%M:%S.%f")[:-3]  # 去掉最后的微秒部分    

    takeoff_str = time_str+">"+"spd 1 500"+"\n"
    takeoff_str += time_str+">"+"alt 1 %s"%(waypoints_high[-2])+"\n"
    takeoff_str += time_str+">"+"hdg 1 23"+"\n"
    

    time_obj = datetime.strptime(time_str, "%H:%M:%S.%f")
    # 在时间上增加一秒
    new_time_obj = time_obj + timedelta(seconds=48)  
    # 将新的时间对象转换回字符串格式
    time_str = new_time_obj.strftime("%H:%M:%S.%f")[:-3]  # 去掉最后的微秒部分      

    add_wpt_str = ''
    for i in range(len(der_so_far_waypoints)):
        add_wpt_str += time_str+">"+"addwpt %s %s %s %s 500\n"%(airplane_acid,der_so_far_waypoints[i][0],der_so_far_waypoints[i][1],waypoints_high[i],)
    
 

    scn_str = cre_str + '\n' + takeoff_str  + add_wpt_str 

    with open('Valiation.scn', 'w', encoding='utf-8') as file:
    # 将文本写入文件
        file.write(scn_str)


def GenerateMSFSXml(runway_name,so_far_waypoints):
    #生成ADE2020可以加载的xml，然后将其转为MSFS可以读取的bgl
    pass

def transform_obstacle(old_obstacle_list):

    new_obstacle_list = []
    for old_obstacle in old_obstacle_list:
        new_obstacle = Obstacle(
            name=old_obstacle.name,
            lat=old_obstacle.lat,
            lon=old_obstacle.lon,
            alt=old_obstacle.altitude  # Assuming 'alt' refers to 'altitude'
        )
        new_obstacle_list.append(new_obstacle)
    return new_obstacle_list

def point_to_line_projection(line_start, line_end, point):
    if line_start[0] == line_end[0]:  # 直线垂直于x轴
        projection_point = (line_start[0], point[1])
    elif line_start[1] == line_end[1]:  # 直线水平于x轴
        projection_point = (point[0], line_start[1])
    else:
        # 计算直线上的向量
        line_vector = (line_end[0] - line_start[0], line_end[1] - line_start[1])
        
        # 计算从直线起点到点的向量
        start_to_point_vector = (point[0] - line_start[0], point[1] - line_start[1])
        
        # 计算投影的长度
        projection_length = (start_to_point_vector[0] * line_vector[0] + start_to_point_vector[1] * line_vector[1]) / (line_vector[0] ** 2 + line_vector[1] ** 2)
        
        # 计算投影点的坐标
        projection_point = (line_start[0] + projection_length * line_vector[0], line_start[1] + projection_length * line_vector[1])
    
    return projection_point

#计算障碍物投影点对应的保护区宽度
def cal_protectzero_width(waypoint_start,waypoint_end,projection_point):
    protectzero_width = 0
    rnp_start = waypoint_start.rnp
    rnp_end = waypoint_end.rnp

    protectzero_width_start = 1.5*rnp_start*nmtom+926
    protectzero_width_end = 1.5*rnp_end*nmtom+926



    if rnp_start==rnp_end:
        protectzero_width = protectzero_width_start
    elif rnp_start<rnp_end:
        protectzero_width = protectzero_width_start + (protectzero_width_end-protectzero_width_start)*(projection_point[0]-waypoint_start.mercator_x)/(waypoint_end.mercator_x-waypoint_start.mercator_x)
    else:
        protectzero_width = protectzero_width_end + (protectzero_width_start-protectzero_width_end)*(projection_point[0]-waypoint_end.mercator_x)/(waypoint_start.mercator_x-waypoint_end.mercator_x)
    return protectzero_width

def cal_obstacleiscross(leg):
    waypoint_start = leg.waypoint_start
    waypoint_end = leg.waypoint_end
    IsDerWaypoint = False 
    hor_dangerobstacle_inmain_list = []
    hor_dangerobstacle_insub_list = []
    dangerobstacle_list = []
    obstacle_list = transform_obstacle(config.OBSTACLE_LIST)
    #计算在水平方向有威胁的障碍物
    for runway in config.RUNWAY_LIST.values():
        if waypoint_start.lat == dms_to_dd(runway['der_lat']):
            IsDerWaypoint = True 
    for obstacle in obstacle_list:

        #计算障碍物在航段上的投影点
        line_start = [waypoint_start.mercator_x,waypoint_start.mercator_y]
        line_end = [waypoint_end.mercator_x,waypoint_end.mercator_y]
        point = [obstacle.mercator_x,obstacle.mercator_y]
        projection_point = point_to_line_projection(line_start,line_end,point)
        if min(waypoint_start.mercator_x,waypoint_end.mercator_x)<projection_point[0]<max(waypoint_start.mercator_x,waypoint_end.mercator_x):
            if IsDerWaypoint == False:
                #计算投影点在航段上障碍物的保护区宽
                protectzero_width = cal_protectzero_width(waypoint_start,waypoint_end,projection_point)
                obstacledis_toleg = np.sqrt((projection_point[0]-obstacle.mercator_x)**2+(projection_point[1]-obstacle.mercator_y)**2)
                obstacle.dis2leg = obstacledis_toleg  # 更新障碍物的dis2leg属性
                if obstacledis_toleg<=protectzero_width/2:
                    hor_dangerobstacle_inmain_list.append(obstacle)
                elif protectzero_width/2<=obstacledis_toleg<=protectzero_width:
                    hor_dangerobstacle_insub_list.append(obstacle)
            else:
                protectzero_width = math.tan(math.radians(15)) * np.sqrt((projection_point[0]-waypoint_start.mercator_x)**2+(projection_point[1]-waypoint_start.mercator_y)**2)
                obstacledis_toleg = np.sqrt((projection_point[0]-obstacle.mercator_x)**2+(projection_point[1]-obstacle.mercator_y)**2)
                obstacle.dis2leg = obstacledis_toleg  # 更新障碍物的dis2leg属性
                if obstacledis_toleg<=protectzero_width and protectzero_width<=1852:
                    hor_dangerobstacle_inmain_list.append(obstacle)
                elif 1852<obstacledis_toleg<=protectzero_width:
                    hor_dangerobstacle_insub_list.append(obstacle)

    # 根据dis2leg的值对列表进行排序
    hor_dangerobstacle_inmain_list.sort(key=lambda x: x.dis2leg)
    hor_dangerobstacle_insub_list.sort(key=lambda x: x.dis2leg)
    
    #计算主区在垂直方向有威胁的障碍物
    for hor_dangerobstacle in hor_dangerobstacle_inmain_list:
        line_start = [waypoint_start.mercator_x,waypoint_start.mercator_y]
        line_end = [waypoint_end.mercator_x,waypoint_end.mercator_y]
        point = [hor_dangerobstacle.mercator_x,hor_dangerobstacle.mercator_y]
        projection_point = point_to_line_projection(line_start,line_end,point)
        dis2waypointstart = np.sqrt((projection_point[0]-waypoint_start.mercator_x)**2+(projection_point[1]-waypoint_start.mercator_y)**2)
        OSIheigh = (waypoint_start.alt+5)+(dis2waypointstart*0.025)
        if hor_dangerobstacle.alt>OSIheigh:
            MOC = (leg.sofardis+dis2waypointstart)*0.008
            projection_point_high = waypoint_start.alt + 0.033 * dis2waypointstart
            if hor_dangerobstacle.alt+MOC>projection_point_high:
                dangerobstacle_list.append(hor_dangerobstacle)

    #计算副区在垂直方向有威胁的障碍物
    for hor_dangerobstacle in hor_dangerobstacle_insub_list:
        line_start = [waypoint_start.mercator_x,waypoint_start.mercator_y]
        line_end = [waypoint_end.mercator_x,waypoint_end.mercator_y]
        point = [hor_dangerobstacle.mercator_x,hor_dangerobstacle.mercator_y]
        projection_point = point_to_line_projection(line_start,line_end,point)
        dis2waypointstart = np.sqrt((projection_point[0]-waypoint_start.mercator_x)**2+(projection_point[1]-waypoint_start.mercator_y)**2)
        OSIheigh = (waypoint_start.alt+5)+(dis2waypointstart*0.025)
        protectzero_width = cal_protectzero_width(waypoint_start,waypoint_end,projection_point)
        if hor_dangerobstacle.alt>OSIheigh:
            MOCmain = (leg.sofardis+dis2waypointstart)*0.008
            obstacledis_toleg = np.sqrt((projection_point[0]-obstacle.mercator_x)**2+(projection_point[1]-obstacle.mercator_y)**2)
            MOCsub = (obstacledis_toleg-protectzero_width/2)/protectzero_width/2 * MOCmain
            projection_point_high = waypoint_start.alt + 0.033 * dis2waypointstart
            if hor_dangerobstacle.alt+MOCsub>projection_point_high:
                dangerobstacle_list.append(hor_dangerobstacle)


    return dangerobstacle_list,hor_dangerobstacle_inmain_list,hor_dangerobstacle_insub_list


if __name__ == '__main__':
    
    AIRPORT = "ZUUU"
    Get_Navdata_Airport()


