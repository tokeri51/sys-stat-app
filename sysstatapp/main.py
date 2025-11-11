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
    disk_read_mb = round(disk_io_counters.read_bytes /(1024 **2), 2)
    disk_write_mb = round(disk_io_counters.write_bytes /(1024 **2), 2)
    disk_read_count = disk_io_counters.read_count
    disk_write_count = disk_io_counters.write_count
    return disk_read_mb, disk_write_mb, disk_read_count, disk_write_count

def collect_cpu_usage(interval=0.5, duration=5):
    """Collect CPU usage percentage over a specified duration."""
    start_time = time.time()
    # iterations = int(duration / interval)
    iterations = 20
    cpu_time, cpu_usages = [], []

    # Initial call to psutil.cpu_percent() with interval=0.0 to prime the pump; 
    # the first call always returns 0.0, so this call is discarded.
    psutil.cpu_percent(interval=0.0) 

    for _ in range(iterations):
        time.sleep(interval) # Ensure consistent intervals
        cpu_percent = psutil.cpu_percent(interval=0.0)
        cpu_time.append(time.time() - start_time)
        cpu_usages.append(cpu_percent)
        time.sleep(interval) # Ensure consistent intervals

    return cpu_time, cpu_usages

def plot_cpu_usage():
    cpu_time, cpu_usages = collect_cpu_usage()
    """Plot CPU usage over time and save the figure."""
    plt.figure(figsize=(5, 3))
    plt.style.use('bmh')
    plt.plot(cpu_time, cpu_usages, linestyle='solid', marker='o', color='blue', label="CPU Usage (%)")
    plt.xlabel("Time (s)")
    plt.ylabel("CPU Usage (%)")
    plt.ylim(0, 100)
    plt.xlim(0, max(cpu_time) if cpu_time else 5)
    plt.grid(True)
    plt.tight_layout()
     # generate image bitmap
    buffer = BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    plot_df = base64.b64encode(buffer.getvalue()).decode('utf-8')

    plt.close()
    return plot_df

def collect_process_memory_usage(interval=0.05, duration=5):
    """Collect memory usage of a specific process over a specified duration."""    
    mem_time = []
    mem_percent, mem_used, mem_total = get_mem_percent()
    start_time = time.time()
    while (time.time() - start_time) < duration:
        time.sleep(interval)
        current_time = time.time() - start_time
        mem_percent, mem_used, mem_total = get_mem_percent()
        mem_time.append(current_time)   
        mem_used.append(mem_used / (1024 * 1024))  # Convert to MB
        mem_percent.append(mem_percent)
        
    return mem_time, mem_percent, mem_used, mem_total
    
def plot_memory_usage_pie():
    percent, used, total = get_mem_percent()
    labels = ['Used Memory', 'Free Memory']
    sizes = [ used, total- used]
    colors = ['skyblue', 'lightgreen']
    explode = (0.1, 0)  # explode the 1st slice (Used Memory)
    plt.figure(figsize=(5, 5))
    plt.style.use('bmh')
    plt.pie(sizes, labels=labels, colors=colors, explode=explode, autopct='%1.1f%%', startangle=140)
    plt.title("Memory Usage Distribution")
    plt.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle.
    plt.tight_layout()
    # generate image bitmap
    buffer = BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    plot_df = base64.b64encode(buffer.getvalue()).decode('utf-8')
    plt.close()
    return plot_df

# Function to add value labels on top of bars
def add_labels(x, y):
    for i in range(len(x)):
        plt.text(i, y[i], y[i])  # Placing text slightly above the bar

def plot_bargraph_disk_usage():
    read_mb, write_mb, read_count, write_count = get_disk_usage()
    labels = ['Read Count', 'MB Read', 'Write Count', 'MB Write']
    values = [ read_count, read_mb, write_count, write_mb]
    plt.figure(figsize=(5, 3))
    plt.style.use('ggplot')
    plt.bar(labels, values, color=['skyblue', 'red', 'green', 'orange'])
    plt.title("Disk I/O Statistics")
    plt.ylabel("Count\\MB")
    add_labels(labels, values)
    plt.tight_layout()
    # generate image bitmap
    buffer = BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    plot_df = base64.b64encode(buffer.getvalue()).decode('utf-8')
    plt.close()
    return plot_df


@app.get("/", response_class=HTMLResponse)
async def system_dashboard(request: Request):
    """
    Endpoint to display the system monitoring dashboard.
    Fetches system metrics and renders them in a Jinja2 template.
    """
    print("Fetching system metrics for dashboard...")
    # Fetch system metrics using psutil
    cpu_percent = psutil.cpu_percent(interval=1)
    memory_info = psutil.virtual_memory()
    disk_usage = psutil.disk_usage('/')
    cpu_plot = plot_cpu_usage()
    mem_plot = plot_memory_usage_pie()
    disk_usage_plot = plot_bargraph_disk_usage()

    boot_time = datetime.datetime.fromtimestamp(psutil.boot_time()).strftime("%Y-%m-%d %H:%M:%S")
    # Context dictionary to pass data to the template
    context = {
        "request": request,
        "cpu_percent": cpu_percent,
        "cpu_plot": cpu_plot,
        "memory_total": round(memory_info.total / (1024**3), 2), # GB
        "memory_used": round(memory_info.used / (1024**3), 2),   # GB
        "memory_percent": memory_info.percent,
        "mem_plot": mem_plot,
        "disk_total": round(disk_usage.total / (1024**3), 2),   # GB
        "disk_used": round(disk_usage.used / (1024**3), 2),     # GB
        "disk_percent": disk_usage.percent,
        "disk_usage_plot": disk_usage_plot,
        "boot_time": boot_time,
    }

    return templates.TemplateResponse("dashboard.html", context)
    
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)