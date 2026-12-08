trigger InlineTrigger on Invoice__c (before insert) {
    for (Invoice__c i : Trigger.new) { i.Amount__c = 0; }
}
