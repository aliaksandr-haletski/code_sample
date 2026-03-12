#!/bin/bash
if [[ ! -z $(ls | grep "docker-compose.yml") ]]
then 
        docker-compose -f ./docker-compose.yml down -v
fi

docker system prune -af