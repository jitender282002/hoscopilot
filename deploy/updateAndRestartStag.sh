#!/bin/bash

# any future command that fails will exit the script
set -e

#source the nvm file. In an non
#If you are not using nvm, add the actual path like
# PATH=/home/ubuntu/node/bin:$PATH
#sudo su

cd /var/www/html/
# Making virtual environment
#python3 -m venv env
# for activating virtual environment
#source env/bin/activate
# Pull the code from Developer branch..
#cd syn/

git pull

sudo docker-compose up -d --build 
#echo "celery is running"
#nohup celery -A Syn  worker -l INFO 1>/dev/null 2>/dev/null &
#echo "server is running on 3005"
#nohup python3 manage.py runserver 8001 1>/dev/null 2>/dev/null &
# nohup python3 Syn/manage.py runserver > syn.log & exit 0

