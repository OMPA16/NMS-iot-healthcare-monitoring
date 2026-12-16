# Minimal SNMP v2c agent simulating a healthcare IoT device (pysnmp 4.4)
# OIDs:
# 1.3.6.1.2.1.1.1.0          -> sysDescr   (OctetString)
# 1.3.6.1.2.1.1.3.0          -> sysUpTime  (TimeTicks, maintained by the engine)
# 1.3.6.1.2.1.1.5.0          -> sysName    (OctetString)
# 1.3.6.1.4.1.8072.1.3.2.1.0 -> Heart Rate (Integer, 60..100 bpm)
# 1.3.6.1.4.1.8072.1.3.2.3.0 -> SpO2       (Integer, 92..100 %)

import random

from pysnmp.carrier.asyncore.dgram import udp
from pysnmp.entity import config, engine
from pysnmp.entity.rfc3413 import cmdrsp, context
from pysnmp.proto.rfc1902 import Integer32, OctetString

snmpEngine = engine.SnmpEngine()

# SNMPv2c, community "public", read-only access to the whole tree
config.addTransport(
    snmpEngine,
    udp.domainName,
    udp.UdpTransport().openServerMode(('0.0.0.0', 161)),
)
config.addV1System(snmpEngine, 'my-area', 'public')
config.addVacmUser(snmpEngine, 2, 'my-area', 'noAuthNoPriv', (1, 3, 6), ())

snmpContext = context.SnmpContext(snmpEngine)
mibBuilder = snmpContext.getMibInstrum().getMibBuilder()

# Override the static system-group values the engine already serves
sysDescr, sysName = mibBuilder.importSymbols('__SNMPv2-MIB', 'sysDescr', 'sysName')
sysDescr.syntax = sysDescr.syntax.clone('Simulated ECG Monitor v1.0')
sysName.syntax = sysName.syntax.clone('simulated-iot-1')

# Dynamic vital-sign scalars
MibScalar, MibScalarInstance = mibBuilder.importSymbols(
    'SNMPv2-SMI', 'MibScalar', 'MibScalarInstance'
)


class DynamicInstance(MibScalarInstance):
    def __init__(self, name, syntax, producer):
        MibScalarInstance.__init__(self, name, (0,), syntax)
        self._producer = producer

    def getValue(self, name, idx):
        return self.getSyntax().clone(self._producer())


VITALS = {
    (1, 3, 6, 1, 4, 1, 8072, 1, 3, 2, 1): lambda: random.randint(60, 100),  # Heart Rate
    (1, 3, 6, 1, 4, 1, 8072, 1, 3, 2, 3): lambda: random.randint(92, 100),  # SpO2
}

symbols = {}
for i, (oid, producer) in enumerate(VITALS.items()):
    symbols['vitalScalar%d' % i] = MibScalar(oid, Integer32())
    symbols['vitalInstance%d' % i] = DynamicInstance(oid, Integer32(), producer)
mibBuilder.exportSymbols('__HEALTHCARE-IOT-MIB', **symbols)

cmdrsp.GetCommandResponder(snmpEngine, snmpContext)
cmdrsp.NextCommandResponder(snmpEngine, snmpContext)
cmdrsp.BulkCommandResponder(snmpEngine, snmpContext)

print("SNMP simulator started on 0.0.0.0:161 (community: public)", flush=True)

snmpEngine.transportDispatcher.jobStarted(1)
try:
    snmpEngine.transportDispatcher.runDispatcher()
except KeyboardInterrupt:
    snmpEngine.transportDispatcher.closeDispatcher()
