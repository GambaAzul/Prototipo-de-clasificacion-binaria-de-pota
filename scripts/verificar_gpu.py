try:
    import torch
    print("CUDA disponible:", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("GPU:", torch.cuda.get_device_name(0))
except Exception as error:
    print("PyTorch no está instalado o no pudo verificarse:", error)
