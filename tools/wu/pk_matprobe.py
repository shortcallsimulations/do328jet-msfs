# read-only: node graph of PK_Wings (links) in the paint-kit model r2
import bpy, sys, json
OUT = sys.argv[sys.argv.index('--') + 1:][0]
m = bpy.data.materials['PK_Wings']; nt = m.node_tree
R = {'nodes': [(n.name, n.type, getattr(n, 'operation', None) or getattr(n, 'blend_type', None)) for n in nt.nodes],
     'links': [(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in nt.links]}
json.dump(R, open(OUT, 'w'), indent=1)
