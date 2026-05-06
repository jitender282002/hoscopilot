#!/bin/bash

# any future command that fails will exit the script
set -e

#source the nvm file. In an non
#If you are not using nvm, add the actual path like
# PATH=/home/ubuntu/node/bin:$PATH
#sudo su

cd /var/www/html/acuron-be
# Making virtual environment
#python3 -m venv env
# for activating virtual environment
#source env/bin/activate
# Pull the code from Developer branch..
git pull
sudo docker system prune -f
sudo docker-compose up -d --build 
