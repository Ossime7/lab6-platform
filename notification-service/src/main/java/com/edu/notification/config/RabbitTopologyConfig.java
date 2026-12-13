package com.edu.notification.config;

import org.springframework.amqp.core.*;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class RabbitTopologyConfig {
    public static final String SAGA_EXCHANGE = "edu.saga.exchange";
    public static final String CONFIRMED_QUEUE = "enrollment.confirmed.queue";
    public static final String CONFIRMED_ROUTING_KEY = "enrollment.confirmed";
    public static final String DLX_EXCHANGE_NAME = "edu.dlx.exchange";
    public static final String DLQ_ROUTING_KEY = "enrollment.dlq";
    public static final String DLQ_QUEUE_NAME = "enrollment.created.dlq";

    @Bean public DirectExchange sagaExchange() { return ExchangeBuilder.directExchange(SAGA_EXCHANGE).durable(true).build(); }
    @Bean public DirectExchange dlxExchange() { return ExchangeBuilder.directExchange(DLX_EXCHANGE_NAME).durable(true).build(); }
    @Bean public Queue confirmedQueue() { return QueueBuilder.durable(CONFIRMED_QUEUE).withArgument("x-dead-letter-exchange", DLX_EXCHANGE_NAME).withArgument("x-dead-letter-routing-key", DLQ_ROUTING_KEY).build(); }
    @Bean public Queue dlqQueue() { return QueueBuilder.durable(DLQ_QUEUE_NAME).build(); }
    @Bean public Binding confirmedBinding() { return BindingBuilder.bind(confirmedQueue()).to(sagaExchange()).with(CONFIRMED_ROUTING_KEY); }
    @Bean public Binding dlqBinding() { return BindingBuilder.bind(dlqQueue()).to(dlxExchange()).with(DLQ_ROUTING_KEY); }
}
