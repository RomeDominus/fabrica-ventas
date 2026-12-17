import subprocess, sys, os
print("nvidia-smi:")
print(subprocess.run("nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv", shell=True, capture_output=True, text=True).stdout)
import torch
print("torch", torch.__version__, "cuda", torch.cuda.is_available(), torch.version.cuda)
if torch.cuda.is_available():
    print("device:", torch.cuda.get_device_name(0), "capability:", torch.cuda.get_device_capability(0))
print(subprocess.run("df -h /kaggle/working | tail -1", shell=True, capture_output=True, text=True).stdout)
