#!/usr/bin/env python3
"""
Topologia hibrida spine-leaf para Mininet:
  - 2 spines: OVSSwitch puro OpenFlow 1.3, controlados por OpenDaylight (remoto)
  - 3 leaf:   OVSBridge en modo standalone (switching normal, MAC learning),
              SIN controlador, con STP habilitado para evitar el loop
              que genera el full-mesh leaf-spine (leaf1-spine1-leaf2-spine2-leaf1)
  - 9 hosts:  3 por cada leaf, IP etiquetada 10.0.<leaf>.<host>/16
              (mascara /16 compartida: siguen en un unico dominio L2/ARP,
              el segundo octeto solo identifica el leaf para lectura)

Uso:
    sudo python3 spine_leaf_topo.py
    (ajusta ODL_IP y ODL_PORT abajo antes de correrlo)
"""

from mininet.net import Mininet
from mininet.node import RemoteController, OVSSwitch, OVSBridge
from mininet.cli import CLI
from mininet.link import TCLink
from mininet.log import setLogLevel, info

# --- Ajusta esto segun donde corra tu instancia de OpenDaylight ---
ODL_IP = '127.0.0.1'
ODL_PORT = 6653   # puerto OpenFlow que expone ODL (openflowplugin), no el 8181 de RESTCONF


def build():
    net = Mininet(controller=None, link=TCLink, autoSetMacs=True)

    info('*** Agregando controlador remoto (OpenDaylight)\n')
    c0 = net.addController('c0', controller=RemoteController,
                            ip=ODL_IP, port=ODL_PORT)

    info('*** Agregando spines (OpenFlow puro, bajo ODL)\n')
    s1 = net.addSwitch('s1', cls=OVSSwitch, protocols='OpenFlow13')
    s2 = net.addSwitch('s2', cls=OVSSwitch, protocols='OpenFlow13')

    info('*** Agregando leafs (switching normal, sin controlador, STP activo)\n')
    # stp=True es clave: sin esto, el full-mesh leaf-spine hace loop y
    # se genera una tormenta de broadcast casi de inmediato.
    l1 = net.addSwitch('l1', cls=OVSBridge, stp=True)
    l2 = net.addSwitch('l2', cls=OVSBridge, stp=True)
    l3 = net.addSwitch('l3', cls=OVSBridge, stp=True)
    leafs = [l1, l2, l3]

    info('*** Agregando hosts (3 por leaf, IP etiquetada por leaf, /16 compartida)\n')
    # El segundo octeto identifica el leaf (1, 2, 3) solo para lectura/orden;
    # la mascara sigue siendo /16 asi que TODOS los hosts permanecen en la
    # misma subred IP real (10.0.0.0/16) y el dominio L2 no cambia.
    for i, leaf in enumerate(leafs, start=1):
        for j in range(1, 4):
            hname = 'h%d%d' % (i, j)
            h = net.addHost(hname, ip='10.0.%d.%d/16' % (i, j))
            net.addLink(h, leaf)

    info('*** Conectando cada leaf a AMBOS spines (redundancia)\n')
    for leaf in leafs:
        net.addLink(leaf, s1)
        net.addLink(leaf, s2)

    info('*** Enlaces paralelos adicionales para bonds LACP (uno por leaf)\n')
    # l1<->s1, l2<->s2, l3<->s1: reparte los bonds entre ambos spines.
    # El OTRO uplink de cada leaf (el que NO se duplica aqui) se queda
    # como enlace suelto, protegido por STP, igual que antes.
    net.addLink(l1, s1)
    net.addLink(l2, s2)
    net.addLink(l3, s1)

    info('*** Construyendo e iniciando la red\n')
    net.build()
    c0.start()
    s1.start([c0])
    s2.start([c0])
    for leaf in leafs:
        leaf.start([])  # OVSBridge ignora la lista de controladores

    info('*** Esperando convergencia de STP en los leaf (~30s por defecto)\n')
    info('    Si haces pingall antes de que converja, vas a ver perdidas.\n')

    CLI(net)
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    build()
