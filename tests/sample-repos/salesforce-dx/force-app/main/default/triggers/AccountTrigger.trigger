trigger AccountTrigger on Account (after insert) {
    List<Id> ids = new List<Id>();
    for (Account a : Trigger.new) {
        ids.add(a.Id);
    }
    AccountService.updateTiers(ids);
}
