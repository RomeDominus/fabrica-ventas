import oci, json, time, datetime, sys
from oci.core import ComputeClient
from oci.core.models import (LaunchInstanceDetails, InstanceSourceViaImageDetails,
    LaunchInstanceShapeConfigDetails, CreateVnicDetails)

CFG="/home/user/factibilidad-cine-cpu/.privado/oci/config"
cfg = oci.config.from_file(CFG); cfg['suppress_parameter_logging']=True
T=cfg['tenancy']; comp=ComputeClient(cfg)
ids=json.load(open("/tmp/oci_ids.json"))
IMG="ocid1.image.oc1.us-sanjose-1.aaaaaaaa6nyr5n2qj3e76glhdktsvj2i5wacdbn5b3qcieqgrp454sbgjwrq"
PUB=open("/home/user/factibilidad-cine-cpu/.privado/oci/ssh_nodo.pub").read().strip()
LOG="/home/user/factibilidad-cine-cpu/logs/cazador.log"

def log(m):
    line=f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {m}"
    print(line, flush=True)
    open(LOG,"a").write(line+"\n")

# orden de preferencia: 2/12 completo, y si no, 1/6
PLAN=[(2.0,12.0)]*2+[(1.0,6.0)]

for intento in range(1, 100000):
    ocpus, ram = PLAN[(intento-1) % len(PLAN)]
    try:
        det = LaunchInstanceDetails(
            compartment_id=T, availability_domain=ids["ad"],
            display_name="fabrica-nodo-01", shape="VM.Standard.A1.Flex",
            shape_config=LaunchInstanceShapeConfigDetails(ocpus=ocpus, memory_in_gbs=ram),
            source_details=InstanceSourceViaImageDetails(image_id=IMG, boot_volume_size_in_gbs=50),
            create_vnic_details=CreateVnicDetails(subnet_id=ids["subnet"], assign_public_ip=True),
            metadata={"ssh_authorized_keys": PUB},
        )
        r = comp.launch_instance(det).data
        log(f"### EXITO intento {intento} ({ocpus:g}/{ram:g}): {r.id} estado={r.lifecycle_state}")
        json.dump({"instance": r.id, "ocpus":ocpus, "ram":ram}, open("/tmp/oci_instance.json","w"))
        sys.exit(0)
    except Exception as e:
        s=str(e)
        code="429" if "TooManyRequests" in s else ("CAP" if "capacidad" in s or "capacity" in s.lower() else ("QUOTA" if "Quota" in s or "Limit" in s else "?"))
        if intento % 5 == 0 or code != "CAP":
            log(f"#{intento} {ocpus:g}/{ram:g} -> {code}")
        if code == "QUOTA":
            log("QUOTA EXCEEDED — abortando: " + s[:300]); sys.exit(2)
    time.sleep(45 if code=="CAP" else 90)
