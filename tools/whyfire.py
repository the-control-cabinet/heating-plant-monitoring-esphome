# whyfire.py - every burner / call / zone change in the last 40 min, in time order (read-only)
import sqlite3, time
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
t0 = time.time() - 40 * 60
ents = ['binary_sensor.control_room_esp32_control_room_boiler_burner_on',
        'binary_sensor.control_room_esp32_control_room_opto_in1_boiler_call',
        'binary_sensor.control_room_esp32_control_room_opto_in3_hw_relay_left',
        'binary_sensor.control_room_esp32_control_room_opto_in4_hw_relay_right',
        'binary_sensor.control_room_esp32_control_room_opto_in7_ufh_relay',
        'binary_sensor.control_room_esp32_control_room_opto_in8_radiator_relay',
        'binary_sensor.control_room_esp32_control_room_opto_in5_cylinder_left_valve_drive',
        'binary_sensor.control_room_esp32_control_room_opto_in6_cylinder_right_valve_drive']
ents += ['sensor.ufh_zone_demand_' + z for z in ('kitchen', 'dining_room', 'family_room', 'lounge', 'hall', 'utility_room')]
rows = []
for e in ents:
    for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)):
        rows.append((t, e.replace('binary_sensor.control_room_esp32_control_room_', '').replace('sensor.', ''), s))
# upstairs/any climate entity whose hvac_action changed
for e, in db.execute("select entity_id from states_meta where entity_id like 'climate.%'"):
    for t, a in db.execute("""select s.last_updated_ts, sa.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id
                              left join state_attributes sa on s.attributes_id=sa.attributes_id where m.entity_id=? and s.last_updated_ts>=? order by 1""", (e, t0)):
        if a and '"hvac_action":"heating"' in a.replace(' ', ''):
            rows.append((t, e, 'hvac_action heating'))
for t, e, s in sorted(rows):
    print(time.strftime('%H:%M:%S', time.localtime(t)), ' ', e, ' ', s)
fl = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id='sensor.control_room_esp32_control_room_boiler_flow_temperature' and s.last_updated_ts>=? order by 1", (t0,))]
pk = max(fl, key=lambda x: float(x[1]) if x[1] not in ('unknown', 'unavailable') else 0) if fl else None
if pk: print('\nboiler flow peak %s °C at %s' % (round(float(pk[1]), 1), time.strftime('%H:%M:%S', time.localtime(pk[0]))))
