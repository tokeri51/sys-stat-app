from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import os
import psutil
import datetime
import time
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
import base64
from io import BytesIO 

app = FastAPI()
templates = Jinja2Templates(directory="templates")
# Mount static files directory (stylesheets, images, etc.)
app.mount("/static", StaticFiles(directory="static"), name="static")


# initialize global data lists for plotting
cpu_time, cpu_data = [], []
mem_time = []
mem_percent, mem_used, mem_total = [], [] , []
disk_time = []
disk_read_bytes, disk_write_bytes = [], []
disk_read_count, disk_write_count = [], []

# Set up matplotlib figures and axes
plt.style.use('bmh')
fig_cpu, ax_cpu = plt.subplots()
fig_mem, ax_mem = plt.subplots()
fig_disk, ax_disk = plt.subplots()

ax_cpu.figure.set_size_inches(5, 3)
ax_cpu.set_title("CPU Usage")
ax_cpu.set_xlabel("Time (s)")
ax_cpu.set_ylabel("CPU Usage (%)")

ax_mem.figure.set_size_inches(5, 3)
ax_mem.set_title("Memory Usage")
ax_mem.set_xlabel("Time (s)")
ax_mem.set_ylabel("Memory Usage (%)")

ax_disk.figure.set_size_inches(5, 3)
ax_disk.set_title("Disk Usage")
ax_disk.set_xlabel("Time (s)")
ax_disk.set_ylabel("Disk Usage (%)")

def get_cpu_percent():
    """Get the current CPU usage percentage."""
    return psutil.cpu_percent(interval=1)

def get_mem_percent():
    """Get the current Memory usage percentage."""
    memory_info = psutil.virtual_memory()
    return psutil.virtual_memory().percent, memory_info.used, memory_info.total

def get_disk_usage():
    """Get the current Disk usage percentage."""
    disk_io_counters = psutil.disk_io_counters(perdisk=False)
    disk_read_bytes = disk_io_counters.read_bytes
    disk_write_bytes = disk_io_counters.write_bytes
    disk_read_count = disk_io_counters.read_count
    disk_write_count = disk_io_counters.write_count
    return disk_read_bytes, disk_write_bytes, disk_read_count, disk_write_count

def update_cpu_plot(frame):
    """Update function for CPU usage plot animation."""
    cpu_percent = get_cpu_percent()
    cpu_time.append(frame)
    cpu_data.append(cpu_percent)
    ax_cpu.clear()
    ax_cpu.plot(cpu_time, cpu_data, label="CPU Usage (%)")
    ax_cpu.legend()

def update_memory_plot(frame):
    """Update function for Memory usage plot animation."""
    percent, used, total = get_mem_percent()
    mem_time.append(frame)
    mem_percent.append(percent)
    mem_used.append(used)
    mem_total.append(total)
    ax_mem.clear()
    ax_mem.plot(mem_time, mem_percent, label="Memory Usage (%)", color='orange')
    ax_mem.plot(mem_time, mem_used, label="Memory Used", color='red')
    ax_mem.plot(mem_time, mem_total, label="Memory Total", color='blue')
    ax_mem.legend()

def update_disk_plot(frame):
    """Update function for Disk usage plot animation."""
    # return disk_usage.percent, disk_usage.used, disk_usage.total, disk_read_bytes, disk_write_bytes, disk_read_count, disk_write_count

    read_bytes, write_bytes, read_count, write_count = get_disk_usage()
    disk_time.append(frame)
    disk_read_bytes.append(read_bytes)
    disk_write_bytes.append(write_bytes)   
    disk_read_count.append(read_count)
    disk_write_count.append(write_count)
    ax_disk.clear()
    ax_disk.plot(disk_time, disk_read_bytes, linestyle="dashed", label="Disk Read Bytes", color='cyan')
    ax_disk.plot(disk_time, disk_write_bytes, label="Disk Write Bytes", color='magenta')    
    ax_disk.plot(disk_time, disk_read_count, linestyle="dashed", label="Disk Read Count", color='yellow')
    ax_disk.plot(disk_time, disk_write_count, label="Disk Write Count", color='grey')   
    ax_disk.legend()

@app.get("/", response_class=HTMLResponse)
async def system_dashboard(request: Request):
    """
    Endpoint to display the system monitoring dashboard.
    Fetches system metrics and renders them in a Jinja2 template.
    """
    # Fetch system metrics using psutil
    cpu_percent = psutil.cpu_percent(interval=1)
    memory_info = psutil.virtual_memory()
    disk_usage = psutil.disk_usage('/')

    # Animation functions
    duration = 5  # seconds
    interval = 50  # milliseconds
    frames = int(duration * 1000 / interval)
    ani_cpu = FuncAnimation(fig_cpu, update_cpu_plot, frames=frames, interval=interval)
    ani_mem = FuncAnimation(fig_mem, update_memory_plot, frames=frames, interval=interval)
    ani_disk = FuncAnimation(fig_disk, update_disk_plot, frames=frames, interval=interval)
    plt.tight_layout()
    # plt.show()

    ani_cpu.save(filename='static/images/cpu_plot.gif', writer=PillowWriter(fps=20))
    ani_mem.save(filename='static/images/mem_plot.gif', writer=PillowWriter(fps=20))
    ani_disk.save(filename='static/images/disk_plot.gif', writer=PillowWriter(fps=20))

    boot_time = datetime.datetime.fromtimestamp(psutil.boot_time()).strftime("%Y-%m-%d %H:%M:%S")
    # Context dictionary to pass data to the template
    context = {
        "request": request,
        "cpu_percent": cpu_percent,
        "memory_total": round(memory_info.total / (1024**3), 2), # GB
        "memory_used": round(memory_info.used / (1024**3), 2),   # GB
        "memory_percent": memory_info.percent,
        "disk_total": round(disk_usage.total / (1024**3), 2),   # GB
        "disk_used": round(disk_usage.used / (1024**3), 2),     # GB
        "disk_percent": disk_usage.percent,
        "boot_time": boot_time,
    }

    return templates.TemplateResponse("dashboard.html", context)
    
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)