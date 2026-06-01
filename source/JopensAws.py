# -*- coding: utf-8 -*-
"""
Created on Mon Jan  5 08:45:32 2026
@author: dzh

JopensAws Client for accessing seismic data from Jopens Web Service
This script provides functionality to list seismic stations and download waveform data in MSEED format
"""

import os
import requests
from datetime import datetime, timedelta

class JopensAws():
    """
    Client class for interacting with Jopens Web Service API
    Provides methods to retrieve station information and download waveform data
    """
    
    def __init__(self, base_url):
        """
        Initialize the JopensAws client with base URL
        
        Parameters:
        -----------
        base_url : str
            Base URL of the Jopens Web Service API
        """
        self.base_url = base_url
        self.headers = {"Content-Type": "application/json"}
    
    def menu(self):
        """
        Retrieve and list available seismic stations/channels from the API
        
        Returns:
        --------
        list
            List of station information strings, with header line removed
        """
        # Construct the menu endpoint URL
        menu_url = f"{self.base_url}/jopens-ws/app/aws/menu"

        try:
            # Send GET request to retrieve station list
            response = requests.get(menu_url, headers=self.headers)
            
            # Check if request was successful
            if response.status_code == 200:

                # Split response text into lines
                menu_data = response.text.strip().splitlines()

                # Skip the first line (header) and return remaining data
                menu_data = menu_data[1:]

                return menu_data
            else:
                # Log error if request failed
                print(f"Failed to fetch station list. Status code: {response.status_code}")
                return []
        except requests.exceptions.RequestException as e:
            # Handle network or request errors
            print(f"An error occurred: {e}")
            return []

    def gwfw(self, net=None, sta=None, loc=None, cha=None, beg=None, end=None,
             output_dir="data", filename=None):
        """
        Download waveform data in MSEED format from the API
        
        Parameters:
        -----------
        net : str, optional
            Network code (e.g., 'SD')
        sta : str, optional
            Station code (e.g., 'LQU')
        loc : str, optional
            Location code
        cha : str, optional
            Channel code
        beg : str, optional
            Start time in 'YYYY-MM-DD HH:MM:SS' format
        end : str, optional
            End time in 'YYYY-MM-DD HH:MM:SS' format
        output_dir : str, default='data'
            Directory to save downloaded waveform files
        filename : str, optional
            Custom filename. If None, auto-generated based on parameters
            
        Returns:
        --------
        str or None
            Path to downloaded file if successful, None otherwise
        """
        # Construct the waveform download URL with parameters
        gwfw_url = f"{self.base_url}/jopens-ws/app/aws/gwfw"

        # Append each provided parameter to the URL
        if net:
            gwfw_url += f";net={net}"
        if sta:
            gwfw_url += f";sta={sta}"
        if loc:
            gwfw_url += f";loc={loc}"
        if cha:
            gwfw_url += f";cha={cha}"
        if beg:
            gwfw_url += f";beg={beg}"
        else:
            # Default to 1 minutes ago if no start time specified
            beg = datetime.now() - timedelta(minutes=1)
            beg = beg.strftime('%Y-%m-%d %H:%M:%S')
            gwfw_url += f";beg={beg}"
        if end:
            gwfw_url += f";end={end}"
        else:
            end = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            gwfw_url += f";end={end}"
        
        # Create output directory if it doesn't exist
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        try:
            
            
            # Generate filename if not provided
            if filename is None:
                # Create filename based on station and timestamp
                station_str = f"{net}_{sta}" if net and sta else "all"
                beg = beg.replace(':', '_').replace(' ', '_')
                end = end.replace(':', '_').replace(' ', '_')
                filename = f"{station_str}_{beg}_{end}.mseed"
            
            # Ensure filename has .mseed extension
            if not filename.endswith('.mseed'):
                filename += '.mseed'
            
            # Full path to save the file
            filepath = os.path.join(output_dir, filename)
            
            # Stream download of waveform data
            # print("Starting waveform data download...")
            response = requests.get(gwfw_url, stream=True, headers=self.headers)
            
            # Check response status
            if response.status_code == 200:
                # Get total file size from headers (if available)
                total_size = int(response.headers.get('content-length', 0))
                
                # Write downloaded data to file
                with open(filepath, 'wb') as f:
                    if total_size == 0:
                        # Write entire content at once if size unknown
                        f.write(response.content)
                    else:
                        # Stream download with progress display
                        downloaded = 0
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                                downloaded += len(chunk)
                                # Display download progress
                                progress = (downloaded / total_size) * 100
                                # print(f"Download progress: {progress:.1f}% ({downloaded}/{total_size} bytes)", end="")
                
                # print(f"Download complete! File saved to: {filepath}")
                
                # Display file information
                # file_size = os.path.getsize(filepath)
                # print(f"File size: {file_size} bytes ({file_size/1024:.2f} KB)")
                
                return filepath
            else:
                # Handle download failure
                print(f"Download failed! Status code: {response.status_code}")
                print(f"Response content: {response.text[:200]}...")
                return None
                
        except requests.exceptions.RequestException as e:
            # Handle network or request errors
            print(f"Request error occurred: {e}")
            return None
        except Exception as e:
            # Handle any other unexpected errors
            print(f"An unexpected error occurred: {e}")
            return None


    def pwfw(self, beg=None, end=None, stations=None, output_dir=None, fname=None):
        """
        Download waveform data using POST request to Jopens' `pwfw` interface
        
        Parameters:
        -----------
        beg : str
            Start time for waveform data (format: 'yyyy-mm-dd HH:MM:SS')
        end : str
            End time for waveform data (format: 'yyyy-mm-dd HH:MM:SS')
        stations : list
            List of station information, each element format: 'NETWORK.STATION.LOCATION.CHANNEL'
        output_dir : str
            Directory to save downloaded waveform data
            
        Returns:
        --------
        str or None
            Path to downloaded file if successful, None otherwise
        """
        # Construct full API URL using base URL from class instance
        url = f"{self.base_url}/jopens-ws/app/aws/pwfw"
        
        if not beg:
            # Default to 1 minutes ago if no start time specified
            beg = datetime.now() - timedelta(minutes=1)
            beg = beg.strftime('%Y-%m-%d %H:%M:%S')
        if not end:
            end = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            
        # Prepare request parameters
        # Join station list with spaces as required by the API
        nslc = ' '.join(stations)
        payload = {
            'beg': beg,  # Start time parameter
            'end': end,    # End time parameter
            'nslc': nslc       # Station list parameter
        }
        
        try:
            # Create output directory if it doesn't exist
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)

            if not fname:
                # Generate filename from timestamps
                # Replace colons and spaces with underscores for filesystem compatibility
                beg = beg.replace(':', '_').replace(' ', '_')
                end = end.replace(':', '_').replace(' ', '_')
                
                station_str = []
                for station in stations:
                    net,sta,_,_ = station.split('.')
                    net_sta = f"{net}_{sta}"
                    if net_sta not in station_str:
                        station_str.append(net_sta)
                if len(station_str)==1:
                    sta_str = station_str[0]
                else:
                    sta_str = 'all'
                fname = f"pwfw-{sta_str}_{beg}_{end}.mseed"
                
            filepath = os.path.join(output_dir, fname)
            
            # Send POST request to retrieve waveform data
            # Note: Don't use self.headers as pwfw interface expects form data, not JSON
            response = requests.post(url, data=payload)
            
            # Check if request was successful
            if response.status_code == 200:
                # print(f"Successfully retrieved waveform data: {beg} to {end}")
                
                # Save the received data to the specified directory
                with open(filepath, 'wb') as f:
                    f.write(response.content)
                    
                # Display file information
                # file_size = os.path.getsize(filepath)
                # print(f"Waveform data saved to: {filepath}")
                # print(f"File size: {file_size} bytes ({file_size/1024:.2f} KB)")
                
                return filepath
            else:
                # Log failure details
                print(f"Request failed with status code: {response.status_code}")
                print(f"Response content: {response.text[:200]}...")
                return None
        
        except requests.exceptions.RequestException as e:
            # Handle network-related errors
            print(f"Network request error: {e}")
            return None
        except Exception as e:
            # Handle any other unexpected errors
            print(f"Error occurred while retrieving waveform data: {e}")
            return None