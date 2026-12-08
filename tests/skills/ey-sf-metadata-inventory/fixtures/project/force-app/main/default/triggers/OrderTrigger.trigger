trigger OrderTrigger on Order__c (before insert, after update) {
    new OrderHandler().handle(Trigger.new);
}
